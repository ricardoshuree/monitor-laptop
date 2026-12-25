"""Servidor do monitor: inicia, para, lê a cada 2 segundos e conta os 30 segundos sem página (DET-01 §5.2).

Regras (RQ-1, RQ-3, RQ-4 e RQ-7):
- Ligar o programa não lê nada: só o pedido de iniciar cria o Reader e abre a sessão.
- Uma thread só (a do MonitorService) abre o banco, lê e grava; as outras apenas pedem a ela, por uma fila.
- Cada leitura só é avisada às páginas depois de gravada no banco.
- Sem nenhuma página por 30 segundos (relógio monotônico), a sessão fecha com page_closed e o programa se encerra.
- Falha de leitura ou de gravação para a leitura, tenta fechar a sessão com error e guarda o motivo para a página;
  o programa continua ligado, e iniciar tenta de novo.
"""

from __future__ import annotations

import queue
import sqlite3
import threading
import time
from datetime import datetime
from pathlib import Path
from typing import Callable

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
