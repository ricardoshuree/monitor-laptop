"""Servidor do monitor: inicia, para, lê a cada 2 segundos e conta os 30 segundos sem página (DET-01 §5.2).

Regras (RQ-1, RQ-3, RQ-4 e RQ-7):
- Ligar o programa não lê nada: só o pedido de iniciar cria o Reader e abre a sessão.
- Uma thread só (a do MonitorService) abre o banco, lê e grava; as outras apenas pedem a ela, por uma fila.
- Cada leitura só é avisada às páginas depois de gravada no banco.
- Sem nenhuma página por 30 segundos (relógio monotônico), a sessão fecha com page_closed e o programa se encerra.
- Falha de leitura ou de gravação para a leitura, tenta fechar a sessão com error e guarda o motivo para a página;
  o programa continua ligado, e iniciar tenta de novo.

HTTP (RQ-2, RQ-5, RQ-6 e RQ-8): só em 127.0.0.1:8710. GET / (a página), GET /events (server-sent events), GET /state,
POST /start e POST /stop; o resto é 404. Host estranho é recusado; POST exige Origin deste endereço; /events recusa
outro site. Sem CORS; o Content-Security-Policy só aceita os blocos da própria página e conexões ao próprio endereço.
"""

from __future__ import annotations

import base64
import hashlib
import http.client
import json
import queue
import sqlite3
import sys
import threading
import time
import webbrowser
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Callable
from urllib.parse import urlsplit

from monitor import database
from monitor.database import StorageError
from monitor.reader import Reader, Reading, ReadError

READ_INTERVAL_SECONDS = 2.0
PAGE_GRACE_SECONDS = 30.0
MAX_WAIT_SECONDS = 0.5
REQUEST_TIMEOUT_SECONDS = 15.0


def _now() -> datetime:
    return datetime.now().astimezone()


def _reading_dict(reading: Reading) -> dict:
    return {
        "read_at": reading.read_at.isoformat(),
        "cpu_percent": reading.cpu_percent,
        "memory_percent": reading.memory_percent,
        "memory_used_mb": reading.memory_used_mb,
        "memory_total_mb": reading.memory_total_mb,
    }


class MonitorCore:
    """O estado do monitoramento, usado por uma thread só (a dona da conexão com o banco).

    Não tem thread nem relógio próprio: quem chama tick() de tempos em tempos é o MonitorService (ou o teste, com
    um relógio falso). publish recebe cada aviso para as páginas: {"type": "reading"} ou {"type": "state"}.
    """

    def __init__(
        self,
        conn: sqlite3.Connection,
        reader_factory: Callable[[], Reader] = Reader,
        clock: Callable[[], float] = time.monotonic,
        publish: Callable[[dict], None] | None = None,
        interval: float = READ_INTERVAL_SECONDS,
        grace: float = PAGE_GRACE_SECONDS,
    ) -> None:
        self._conn = conn
        self._reader_factory = reader_factory
        self._clock = clock
        self._publish = publish or (lambda event: None)
        self._interval = interval
        self._grace = grace
        self._reader = None
        self._session_id: int | None = None
        self._running = False
        self._started_at: str | None = None
        self._stopped_at: str | None = None
        self._error: dict | None = None
        self._readings: list[dict] = []
        self._next_read: float | None = None
        self._pages = 0
        # A contagem começa na partida do programa: se nenhuma página abrir, ele se encerra em 30 segundos.
        self._no_page_since: float | None = clock()
        self.exit_requested = False

    @classmethod
    def open(
        cls,
        path: str | Path | None = None,
        timeout: float = database.DEFAULT_TIMEOUT_SECONDS,
        **kwargs,
    ) -> "MonitorCore":
        """Abre o banco e fecha como interrompidas as sessões que ficaram sem fim. Não lê nada."""
        conn = database.open_database(path, timeout=timeout)
        try:
            database.close_interrupted_sessions(conn)
        except StorageError:
            conn.close()
            raise
        return cls(conn, **kwargs)

    def close(self) -> None:
        self._conn.close()

    # --- estado -------------------------------------------------------------------------------------------------

    def snapshot(self, include_readings: bool = True) -> dict:
        """O estado em dados simples (JSON): o botão da página mostra só o que vem daqui."""
        state = {
            "running": self._running,
            "session_id": self._session_id,
            "started_at": self._started_at,
            "stopped_at": self._stopped_at,
            "error": dict(self._error) if self._error else None,
            "pages": self._pages,
        }
        if include_readings:
            state["readings"] = list(self._readings)
        return state

    def _announce_state(self) -> None:
        self._publish({"type": "state", "state": self.snapshot(include_readings=False)})

    # --- iniciar e parar ----------------------------------------------------------------------------------------

    def start(self) -> dict:
        """Inicia a leitura; já lendo, não muda nada. Devolve o estado."""
        if self._running:
            return self.snapshot()
        self._error = None
        self._readings = []
        self._stopped_at = None
        try:
            # Sessão que uma falha anterior deixou aberta fecha como interrompida antes da nova.
            database.close_interrupted_sessions(self._conn)
            self._reader = self._reader_factory()
            started = _now()
            self._session_id = database.start_session(self._conn, started)
        except (ReadError, StorageError) as exc:
            self._reader = None
            self._session_id = None
            self._started_at = None
            self._error = {"kind": "read" if isinstance(exc, ReadError) else "storage", "message": str(exc)}
            self._announce_state()
            return self.snapshot()
        self._started_at = started.isoformat()
        self._running = True
        self._next_read = self._clock() + self._interval
        self._announce_state()
        return self.snapshot()

    def stop(self, reason: str = "button") -> dict:
        """Para a leitura e fecha a sessão com o motivo; já parado, não muda nada. Devolve o estado."""
        if not self._running:
            return self.snapshot()
        self._running = False
        self._reader = None
        self._next_read = None
        stopped = _now()
        self._stopped_at = stopped.isoformat()
        try:
            database.stop_session(self._conn, self._session_id, reason, stopped)
        except StorageError as exc:
            # A sessão fica aberta no banco e fecha como interrompida no próximo iniciar ou na próxima partida.
            self._error = {"kind": "storage", "message": str(exc)}
        self._announce_state()
        return self.snapshot()

    def _fail(self, kind: str, message: str) -> None:
        """Para a leitura por falha: tenta fechar a sessão com error e guarda o motivo para a página."""
        self._running = False
        self._reader = None
        self._next_read = None
        stopped = _now()
        self._stopped_at = stopped.isoformat()
        self._error = {"kind": kind, "message": message}
        if self._session_id is not None:
            try:
                database.stop_session(self._conn, self._session_id, "error", stopped)
            except StorageError:
                pass  # fica aberta no banco; o próximo iniciar a fecha como interrompida
        self._announce_state()

    def fail_unexpected(self, exc: BaseException) -> None:
        """Erro que ninguém previu: para a leitura do mesmo jeito, com o motivo na página."""
        self._fail("internal", f"erro inesperado: {exc!r}")

    # --- páginas ------------------------------------------------------------------------------------------------

    def page_opened(self) -> None:
        self._pages += 1
        self._no_page_since = None

    def page_closed(self) -> None:
        if self._pages > 0:
            self._pages -= 1
        if self._pages == 0 and self._no_page_since is None:
            self._no_page_since = self._clock()

    # --- o passo do relógio -------------------------------------------------------------------------------------

    def seconds_until_next(self) -> float:
        """Quanto falta para a próxima leitura ou para o fim da contagem (no máximo MAX_WAIT_SECONDS)."""
        now = self._clock()
        waits = [MAX_WAIT_SECONDS]
        if self._running and self._next_read is not None:
            waits.append(self._next_read - now)
        if self._no_page_since is not None:
            waits.append(self._no_page_since + self._grace - now)
        return max(0.0, min(waits))

    def tick(self) -> None:
        """Lê e grava se chegou a hora; encerra se a contagem sem página chegou a 30 segundos."""
        now = self._clock()
        if self._no_page_since is not None and now - self._no_page_since >= self._grace:
            if self._running:
                self.stop("page_closed")
            self.exit_requested = True
            return
        if self._running and self._next_read is not None and now >= self._next_read:
            self._read_and_save()
            if not self._running:
                return  # a leitura falhou e parou
            # Depois de uma suspensão, segue do próximo ciclo: sem leituras em rajada para compensar.
            self._next_read += self._interval
            if self._next_read <= now:
                self._next_read = now + self._interval

    def _read_and_save(self) -> None:
        try:
            reading = self._reader.read()
        except ReadError as exc:
            self._fail("read", str(exc))
            return
        try:
            database.save_reading(self._conn, self._session_id, reading)
        except StorageError as exc:
            self._fail("storage", str(exc))
            return
        item = _reading_dict(reading)
        self._readings.append(item)
        self._publish({"type": "reading", "reading": item})


class MonitorService:
    """A thread dona do banco: recebe os pedidos das outras threads por uma fila e avisa as páginas inscritas."""

    def __init__(
        self,
        db_path: str | Path | None = None,
        reader_factory: Callable[[], Reader] = Reader,
        clock: Callable[[], float] = time.monotonic,
        interval: float = READ_INTERVAL_SECONDS,
        grace: float = PAGE_GRACE_SECONDS,
        timeout: float = database.DEFAULT_TIMEOUT_SECONDS,
        on_exit: Callable[[], None] | None = None,
    ) -> None:
        self._db_path = db_path
        self._core_kwargs = {
            "reader_factory": reader_factory,
            "clock": clock,
            "interval": interval,
            "grace": grace,
            "timeout": timeout,
        }
        self._on_exit = on_exit
        self._commands: queue.Queue = queue.Queue()
        self._subscribers: list[queue.Queue] = []  # só a thread do serviço mexe nesta lista
        self._ready = threading.Event()
        self._exited = threading.Event()
        self._open_error: BaseException | None = None
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        """Liga a thread e espera o banco abrir; banco que não abre levanta StorageError aqui."""
        self._thread = threading.Thread(target=self._run, name="monitor-service", daemon=True)
        self._thread.start()
        self._ready.wait()
        if self._open_error is not None:
            raise self._open_error

    @property
    def exited(self) -> bool:
        return self._exited.is_set()

    def wait_until_exit(self, timeout: float | None = None) -> bool:
        return self._exited.wait(timeout)

    # --- pedidos das outras threads -----------------------------------------------------------------------------

    def _request(self, name: str, arg=None):
        """Manda o pedido à thread do serviço e espera a resposta; com o serviço encerrado, devolve None."""
        if self._exited.is_set():
            return None
        reply: queue.Queue = queue.Queue()
        self._commands.put((name, arg, reply))
        deadline = time.monotonic() + REQUEST_TIMEOUT_SECONDS
        while time.monotonic() < deadline:
            try:
                return reply.get(timeout=0.1)
            except queue.Empty:
                if self._exited.is_set():
                    try:
                        return reply.get_nowait()
                    except queue.Empty:
                        return None
        return None

    def request_start(self) -> dict | None:
        return self._request("start")

    def request_stop(self) -> dict | None:
        return self._request("stop")

    def state(self) -> dict | None:
        return self._request("state")

    def subscribe(self):
        """Inscreve uma página: devolve (fila de avisos, estado com as leituras desde o último iniciar) ou None."""
        return self._request("subscribe")

    def unsubscribe(self, events: queue.Queue) -> None:
        self._request("unsubscribe", events)

    def shutdown(self, timeout: float = 5.0) -> None:
        """Encerra a thread (fecha a sessão aberta como interrompida) e espera o fim."""
        if not self._exited.is_set():
            self._commands.put(("shutdown", None, None))
        self._exited.wait(timeout)

    # --- a thread -----------------------------------------------------------------------------------------------

    def _broadcast(self, event: dict) -> None:
        for events in self._subscribers:
            events.put(event)

    def _handle(self, core: MonitorCore, name: str, arg):
        if name == "start":
            return core.start()
        if name == "stop":
            return core.stop("button")
        if name == "state":
            return core.snapshot(include_readings=False)
        if name == "subscribe":
            events: queue.Queue = queue.Queue()
            self._subscribers.append(events)
            core.page_opened()
            return events, core.snapshot()
        if name == "unsubscribe":
            if arg in self._subscribers:
                self._subscribers.remove(arg)
                core.page_closed()
            return None
        raise ValueError(f"pedido desconhecido: {name!r}")

    def _run(self) -> None:
        try:
            core = MonitorCore.open(self._db_path, publish=self._broadcast, **self._core_kwargs)
        except BaseException as exc:
            self._open_error = exc
            self._exited.set()
            self._ready.set()
            return
        self._ready.set()
        try:
            while not core.exit_requested:
                try:
                    command = self._commands.get(timeout=core.seconds_until_next())
                except queue.Empty:
                    command = None
                if command is not None:
                    name, arg, reply = command
                    if name == "shutdown":
                        if core.snapshot(include_readings=False)["running"]:
                            core.stop("interrupted")
                        break
                    try:
                        result = self._handle(core, name, arg)
                    except Exception as exc:
                        core.fail_unexpected(exc)
                        result = core.snapshot(include_readings=False)
                    reply.put(result)
                try:
                    core.tick()
                except Exception as exc:
                    core.fail_unexpected(exc)
        finally:
            core.close()
            self._exited.set()
            for events in self._subscribers:
                events.put(None)  # fim: as conexões das páginas se fecham
            self._subscribers.clear()
            if self._on_exit is not None:
                self._on_exit()


# --- HTTP (RQ-2, RQ-5, RQ-6 e RQ-8) ----------------------------------------------------------------------------------

APP_NAME = "monitor-laptop"
HOST = "127.0.0.1"
PORT = 8710
PAGE_PATH = Path(__file__).with_name("page.html")
HEARTBEAT_SECONDS = 2.0
MAX_BODY_BYTES = 1024


def _inline_hash(html: str, tag: str) -> str:
    """Hash sha256 do bloco <tag> da página, para o Content-Security-Policy aceitar só ele."""
    start = html.index(f"<{tag}>") + len(tag) + 2
    end = html.index(f"</{tag}>", start)
    digest = hashlib.sha256(html[start:end].encode("utf-8")).digest()
    return "'sha256-" + base64.b64encode(digest).decode("ascii") + "'"


def load_page(path: Path = PAGE_PATH) -> tuple[bytes, str]:
    """Lê a página (fim de linha LF, como o navegador vê) e monta o Content-Security-Policy dela."""
    html = path.read_text(encoding="utf-8").replace("\r\n", "\n")
    csp = "; ".join(
        [
            "default-src 'none'",
            f"script-src {_inline_hash(html, 'script')}",
            f"style-src {_inline_hash(html, 'style')}",
            "connect-src 'self'",
            "base-uri 'none'",
            "form-action 'none'",
            "frame-ancestors 'none'",
        ]
    )
    return html.encode("utf-8"), csp


class MonitorHTTPServer(ThreadingHTTPServer):
    """Servidor HTTP só em 127.0.0.1; cada pedido numa thread, que pede ao MonitorService."""

    daemon_threads = True
    allow_reuse_address = False

    def __init__(self, service: MonitorService, port: int) -> None:
        self.service = service
        self.page, self.csp = load_page()
        super().__init__((HOST, port), MonitorRequestHandler)

    def handle_error(self, request, client_address) -> None:
        """Conexão derrubada pelo navegador (aba fechada) não é erro; o resto segue o padrão da biblioteca."""
        if isinstance(sys.exc_info()[1], ConnectionError):
            return
        super().handle_error(request, client_address)

    def allowed_hosts(self) -> set[str]:
        port = self.server_address[1]
        return {f"127.0.0.1:{port}", f"localhost:{port}"}

    def allowed_origins(self) -> set[str]:
        return {f"http://{host}" for host in self.allowed_hosts()}


def make_server(service: MonitorService, host: str = HOST, port: int = PORT) -> MonitorHTTPServer:
    """Cria o servidor; só aceita 127.0.0.1 (RQ-6). port=0: o sistema escolhe uma porta livre (testes)."""
    if host != HOST:
        raise ValueError(f"o monitor só atende em {HOST}, não em {host!r}")
    return MonitorHTTPServer(service, port)


class MonitorRequestHandler(BaseHTTPRequestHandler):
    server: MonitorHTTPServer
    server_version = "monitor-laptop"
    sys_version = ""
    protocol_version = "HTTP/1.1"

    def log_message(self, format, *args) -> None:  # noqa: A002 - nome da biblioteca
        pass  # a janela preta não se enche de linhas a cada pedido

    # --- respostas ----------------------------------------------------------------------------------------------

    def _common_headers(self) -> None:
        self.send_header("Content-Security-Policy", self.server.csp)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cache-Control", "no-store")

    def _send(self, status: int, body: bytes, content_type: str) -> None:
        self.send_response(status)
        self._common_headers()
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_json(self, status: int, data) -> None:
        self._send(status, json.dumps(data, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

    def _send_text(self, status: int, text: str) -> None:
        self._send(status, text.encode("utf-8"), "text/plain; charset=utf-8")

    # --- conferências de segurança (RQ-6) -----------------------------------------------------------------------

    def _host_ok(self) -> bool:
        return self.headers.get("Host", "") in self.server.allowed_hosts()

    def _origin_ok(self, required: bool) -> bool:
        origin = self.headers.get("Origin")
        if origin is None:
            return not required
        return origin in self.server.allowed_origins()

    def _fetch_site_ok(self) -> bool:
        site = self.headers.get("Sec-Fetch-Site")
        return site is None or site == "same-origin"

    def _path(self) -> str:
        return urlsplit(self.path).path

    # --- caminhos -----------------------------------------------------------------------------------------------

    def do_GET(self) -> None:
        if not self._host_ok():
            self._send_text(403, "recusado: endereço diferente de 127.0.0.1")
            return
        path = self._path()
        if path == "/":
            self._send(200, self.server.page, "text/html; charset=utf-8")
        elif path == "/state":
            state = self.server.service.state()
            if state is None:
                self._send_text(503, "o programa está encerrando")
                return
            self._send_json(200, {"app": APP_NAME, "state": state})
        elif path == "/events":
            self._events()
        else:
            self._send_text(404, "não encontrado")

    def do_POST(self) -> None:
        if not self._host_ok() or not self._origin_ok(required=True):
            self._send_text(403, "recusado: pedido de fora desta página")
            return
        length = self.headers.get("Content-Length", "0")
        try:
            size = int(length)
        except ValueError:
            self._send_text(400, "Content-Length inválido")
            return
        if size < 0 or size > MAX_BODY_BYTES:
            self._send_text(413, "corpo grande demais")
            return
        if size:
            self.rfile.read(size)
        path = self._path()
        if path == "/start":
            state = self.server.service.request_start()
        elif path == "/stop":
            state = self.server.service.request_stop()
        else:
            self._send_text(404, "não encontrado")
            return
        if state is None:
            self._send_text(503, "o programa está encerrando")
            return
        state.pop("readings", None)
        self._send_json(200, state)

    def _events(self) -> None:
        """Server-sent events: o estado e as leituras desde o último iniciar; depois, cada novidade."""
        if not self._origin_ok(required=False) or not self._fetch_site_ok():
            self._send_text(403, "recusado: pedido de outro site")
            return
        subscribed = self.server.service.subscribe()
        if subscribed is None:
            self._send_text(503, "o programa está encerrando")
            return
        events, snapshot = subscribed
        try:
            self.send_response(200)
            self._common_headers()
            self.send_header("Content-Type", "text/event-stream; charset=utf-8")
            self.send_header("Connection", "close")
            self.end_headers()
            self.close_connection = True
            self._write_event({"type": "snapshot", "state": snapshot})
            while True:
                try:
                    event = events.get(timeout=HEARTBEAT_SECONDS)
                except queue.Empty:
                    # Sinal de vida: é na tentativa de envio que a página fechada é percebida.
                    self.wfile.write(b": vivo\n\n")
                    self.wfile.flush()
                    continue
                if event is None:
                    self._write_event({"type": "closed"})
                    break
                self._write_event(event)
        except OSError:
            pass  # a página fechou a conexão
        finally:
            self.server.service.unsubscribe(events)

    def _write_event(self, event: dict) -> None:
        data = json.dumps(event, ensure_ascii=False)
        self.wfile.write(f"data: {data}\n\n".encode("utf-8"))
        self.wfile.flush()


# --- a partida: python -m monitor.server (DET-01 §5.2 e §6) --------------------------------------------------------


def probe_port(port: int, timeout: float = 2.0) -> str:
    """Quem ocupa a porta: "monitor" (este programa, conferido por /state) ou "other"."""
    try:
        conn = http.client.HTTPConnection(HOST, port, timeout=timeout)
        try:
            conn.request("GET", "/state", headers={"Host": f"{HOST}:{port}"})
            response = conn.getresponse()
            data = json.loads(response.read().decode("utf-8"))
        finally:
            conn.close()
    except (OSError, ValueError, http.client.HTTPException):
        return "other"
    if isinstance(data, dict) and data.get("app") == APP_NAME:
        return "monitor"
    return "other"


def main(
    port: int = PORT,
    db_path: str | Path | None = None,
    browser: Callable[[str], object] = webbrowser.open,
    reader_factory: Callable[[], Reader] = Reader,
    grace: float = PAGE_GRACE_SECONDS,
    out: Callable[[str], None] = print,
) -> int:
    """Liga o monitor e abre a página; devolve 0 no fim normal e 1 com erro (o motivo vai para out)."""
    url = f"http://{HOST}:{port}"
    service = MonitorService(db_path, reader_factory=reader_factory, grace=grace)
    # A porta vem antes do banco: um segundo monitor não pode abrir o banco nem fechar a sessão do primeiro.
    try:
        httpd = make_server(service, HOST, port)
    except OSError as exc:
        if probe_port(port) == "monitor":
            out(f"O monitor já está ligado em {url}. Abrindo a página.")
            browser(url)
            return 0
        out(f"A porta {port} está ocupada por outro programa ({exc}).")
        out("Feche esse programa e abra o monitor de novo.")
        return 1
    serving = False
    try:
        try:
            service.start()
        except StorageError as exc:
            out(f"Não foi possível abrir o banco de dados: {exc}")
            return 1
        thread = threading.Thread(target=httpd.serve_forever, name="monitor-http", daemon=True)
        thread.start()
        serving = True
        out(f"Monitor do laptop ligado em {url}")
        out("A leitura só começa quando você apertar Iniciar na página.")
        out("Fechar esta janela encerra o programa.")
        browser(url)
        try:
            # Espera em passos curtos: no Windows, uma espera sem prazo não deixa o Ctrl+C interromper.
            while not service.wait_until_exit(0.5):
                pass
            out(f"Monitor encerrado: {grace:g} segundos sem nenhuma página aberta.")
        except KeyboardInterrupt:
            service.shutdown()
            out("Monitor encerrado pelo Ctrl+C.")
        return 0
    finally:
        if serving:
            httpd.shutdown()
        httpd.server_close()


if __name__ == "__main__":
    sys.exit(main())
