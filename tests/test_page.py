"""Servidor HTTP e página (DET-01 RQ-1, RQ-2, RQ-5, RQ-6, RQ-7 e RQ-8).

Porta livre escolhida pelo sistema, banco em pasta temporária e Reader falso: nada toca em dados\\ nem na porta 8710.
"""

from __future__ import annotations

import base64
import hashlib
import http.client
import json
import re
import socket
import sqlite3
import threading
import time
from pathlib import Path

import pytest

from monitor.server import APP_NAME, PAGE_PATH, MonitorService, make_server
from tests.test_server import ReaderFactory


def query(db_path, sql, params=()):
    conn = sqlite3.connect(db_path)
    try:
        return conn.execute(sql, params).fetchall()
    finally:
        conn.close()


class Running:
    def __init__(self, tmp_path, interval=0.05, grace=30.0):
        self.db_path = tmp_path / "dados" / "monitor.db"
        self.factory = ReaderFactory()
        self.service = MonitorService(self.db_path, reader_factory=self.factory, interval=interval, grace=grace)
        self.service.start()
        self.httpd = make_server(self.service, "127.0.0.1", 0)
        self.port = self.httpd.server_address[1]
        self.origin = f"http://127.0.0.1:{self.port}"
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.thread.start()

    def request(self, method, path, headers=None, host=None, body=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        conn.putrequest(method, path, skip_host=True, skip_accept_encoding=True)
        conn.putheader("Host", host if host is not None else f"127.0.0.1:{self.port}")
        for name, value in (headers or {}).items():
            conn.putheader(name, value)
        data = body.encode() if body else b""
        if method == "POST":
            conn.putheader("Content-Length", str(len(data)))
        conn.endheaders(data or None)
        response = conn.getresponse()
        payload = response.read()
        conn.close()
        return response, payload

    def post(self, path, origin="__self__", **kwargs):
        headers = kwargs.pop("headers", {})
        if origin == "__self__":
            origin = self.origin
        if origin is not None:
            headers["Origin"] = origin
        return self.request("POST", path, headers=headers, **kwargs)

    def close(self):
        self.httpd.shutdown()
        self.httpd.server_close()
        self.service.shutdown()


@pytest.fixture
def running(tmp_path):
    app = Running(tmp_path)
    yield app
    app.close()


def open_events(app, headers=None):
    """Abre /events num socket cru e devolve (socket, arquivo de leitura) depois do cabeçalho 200."""
    sock = socket.create_connection(("127.0.0.1", app.port), timeout=10)
    lines = [f"GET /events HTTP/1.1", f"Host: 127.0.0.1:{app.port}", "Accept: text/event-stream"]
    for name, value in (headers or {}).items():
        lines.append(f"{name}: {value}")
    sock.sendall(("\r\n".join(lines) + "\r\n\r\n").encode())
    stream = sock.makefile("rb")
    status = stream.readline().decode()
    while stream.readline() not in (b"\r\n", b"\n", b""):
        pass
    return sock, stream, status


def close_events(sock, stream):
    """Fecha a conexão de verdade: o arquivo do makefile também segura o socket."""
    stream.close()
    sock.close()


def next_message(stream):
    """Lê a próxima mensagem data: (ignora os sinais de vida, que são comentários)."""
    data = []
    while True:
        line = stream.readline()
        if not line:
            return None
        line = line.decode().rstrip("\r\n")
        if line.startswith("data:"):
            data.append(line[5:].strip())
        elif line == "" and data:
            return json.loads("\n".join(data))


def wait_for(predicate, timeout=10.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(0.02)
    return False


# --- abrir e recarregar não iniciam --------------------------------------------------------------------------------


def test_get_page_and_reload_do_not_start(running):
    for _ in range(3):
        response, body = running.request("GET", "/")
        assert response.status == 200
        assert response.getheader("Content-Type").startswith("text/html")
        assert b"Monitor do laptop" in body
    assert running.factory.created == []
    assert query(running.db_path, "SELECT COUNT(*) FROM sessions") == [(0,)]
    response, body = running.request("GET", "/state")
    assert json.loads(body)["state"]["running"] is False


def test_state_has_program_name(running):
    response, body = running.request("GET", "/state")
    assert response.status == 200
    data = json.loads(body)
    assert data["app"] == APP_NAME
    assert data["state"]["running"] is False


def test_server_listens_only_on_localhost(running):
    assert running.httpd.server_address[0] == "127.0.0.1"
    with pytest.raises(ValueError):
        make_server(running.service, "0.0.0.0", 0)


# --- iniciar e parar pelo POST -------------------------------------------------------------------------------------


def test_post_start_and_stop_with_own_origin(running):
    response, body = running.post("/start")
    assert response.status == 200
    assert json.loads(body)["running"] is True
    response, body = running.post("/start")
    assert json.loads(body)["running"] is True
    assert query(running.db_path, "SELECT COUNT(*) FROM sessions") == [(1,)]
    response, body = running.post("/stop", origin=f"http://localhost:{running.port}",
                                  host=f"localhost:{running.port}")
    assert response.status == 200
    assert json.loads(body)["running"] is False
    assert query(running.db_path, "SELECT stop_reason FROM sessions") == [("button",)]


@pytest.mark.parametrize("origin", [None, "https://example.com", "null", "http://127.0.0.1:1"])
def test_post_without_own_origin_is_refused(running, origin):
    for path in ("/start", "/stop"):
        response, _ = running.post(path, origin=origin)
        assert response.status == 403
    assert running.factory.created == []
    assert query(running.db_path, "SELECT COUNT(*) FROM sessions") == [(0,)]


@pytest.mark.parametrize("host", ["evil.example:8710", "evil.example", "127.0.0.1:1", "", "192.168.0.10:8710"])
def test_strange_host_is_refused(running, host):
    response, _ = running.request("GET", "/", host=host)
    assert response.status == 403
    response, _ = running.request("GET", "/state", host=host)
    assert response.status == 403
    response, _ = running.post("/start", host=host)
    assert response.status == 403
    assert running.factory.created == []


def test_unknown_paths_are_404(running):
    for path in ("/favicon.ico", "/page.html", "/start", "/../monitor/server.py"):
        response, _ = running.request("GET", path)
        assert response.status == 404
    response, _ = running.post("/outro")
    assert response.status == 404


def test_no_cors_and_csp_on_responses(running):
    for method, path in (("GET", "/"), ("GET", "/state")):
        response, _ = running.request(method, path, headers={"Origin": "https://example.com"})
        assert response.getheader("Access-Control-Allow-Origin") is None
        assert response.getheader("Content-Security-Policy")
    response, _ = running.post("/start")
    assert response.getheader("Access-Control-Allow-Origin") is None


# --- /events -------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "headers",
    [
        {"Origin": "https://example.com"},
        {"Sec-Fetch-Site": "cross-site"},
        {"Sec-Fetch-Site": "same-site"},
        {"Sec-Fetch-Site": "none"},
    ],
)
def test_events_from_other_site_are_refused(running, headers):
    sock, stream, status = open_events(running, headers)
    close_events(sock, stream)
    assert " 403 " in status
    assert running.service.state()["pages"] == 0


def test_events_same_origin_counts_as_page(running):
    sock, stream, status = open_events(
        running, {"Origin": running.origin, "Sec-Fetch-Site": "same-origin"}
    )
    try:
        assert " 200 " in status
        first = next_message(stream)
        assert first["type"] == "snapshot"
        assert first["state"]["running"] is False
        assert first["state"]["readings"] == []
        assert running.service.state()["pages"] == 1
    finally:
        close_events(sock, stream)


def test_new_connection_gets_session_readings_then_news(running):
    running.post("/start")
    assert wait_for(lambda: query(running.db_path, "SELECT COUNT(*) FROM readings")[0][0] >= 3)
    sock, stream, status = open_events(running)
    try:
        snapshot = next_message(stream)
        assert snapshot["type"] == "snapshot"
        assert snapshot["state"]["running"] is True
        assert len(snapshot["state"]["readings"]) >= 3
        news = next_message(stream)
        assert news["type"] == "reading"
        assert set(news["reading"]) == {
            "read_at", "cpu_percent", "memory_percent", "memory_used_mb", "memory_total_mb"
        }
    finally:
        close_events(sock, stream)


def test_closed_connection_is_noticed(running):
    sock, stream, status = open_events(running)
    assert next_message(stream)["type"] == "snapshot"
    assert running.service.state()["pages"] == 1
    closed_at = time.monotonic()
    close_events(sock, stream)
    assert wait_for(lambda: running.service.state()["pages"] == 0, timeout=15)
    noticed = time.monotonic() - closed_at
    print(f"conexão fechada percebida em {noticed:.2f} s")
    assert noticed < 10


def test_heartbeat_every_two_seconds_while_stopped(running):
    sock, stream, status = open_events(running)
    try:
        assert next_message(stream)["type"] == "snapshot"
        started = time.monotonic()
        line = stream.readline()
        while line in (b"\r\n", b"\n"):
            line = stream.readline()
        assert line.startswith(b":")
        assert time.monotonic() - started < 3.0
    finally:
        close_events(sock, stream)


def test_events_tell_page_when_program_ends(tmp_path):
    app = Running(tmp_path)
    try:
        sock, stream, status = open_events(app)
        assert next_message(stream)["type"] == "snapshot"
        app.service.shutdown()
        assert next_message(stream) == {"type": "closed"}
        close_events(sock, stream)
    finally:
        app.httpd.shutdown()
        app.httpd.server_close()


# --- a página ------------------------------------------------------------------------------------------------------


def page_text():
    return PAGE_PATH.read_text(encoding="utf-8")


def test_page_has_no_external_address_nor_design_tooling():
    text = page_text()
    assert not re.search(r"https?://", text)
    assert not re.search(r"""(src|href|action)\s*=\s*["']?//""", text)
    assert "@import" not in text
    for forbidden in ("support.js", "x-dc", "sc-if", "DCLogic", "helmet", "Math.sin", "{{"):
        assert forbidden not in text, forbidden


def test_page_never_writes_server_text_as_html():
    text = page_text()
    for forbidden in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "eval("):
        assert forbidden not in text, forbidden
    assert "textContent" in text


def test_page_follows_approved_design():
    text = page_text()
    for expected in (
        "Monitor do laptop",
        "Desde o último Iniciar",
        "O gráfico aparece quando você apertar Iniciar.",
        "O programa foi encerrado. Abra de novo pelo abrir-monitor.cmd.",
        "A leitura parou.",
        "Parado. Nada está sendo lido.",
        "Lendo há ",
        "Parado por erro, depois de ",
        "Parado. A última sessão durou ",
        "#eef1f4", "#17202a", "#46525f", "#1b57b0", "#a84a06", "#fdeceb", "#a3231c", "#7c1a15", "#cfd6dd",
        'stroke-dasharray="9 5"',
        'viewBox="0 0 1000 260"',
        "font-size: 76px",
    ):
        assert expected in text, expected
    assert "6000" in text  # pausa de mais de 6 segundos quebra a linha


def test_csp_hashes_match_inline_blocks(running):
    response, body = running.request("GET", "/")
    csp = response.getheader("Content-Security-Policy")
    html = body.decode("utf-8")
    for tag, directive in (("script", "script-src"), ("style", "style-src")):
        blocks = re.findall(rf"<{tag}>(.*?)</{tag}>", html, flags=re.S)
        assert len(blocks) == 1
        digest = base64.b64encode(hashlib.sha256(blocks[0].encode("utf-8")).digest()).decode()
        assert f"'sha256-{digest}'" in csp.split(directive, 1)[1].split(";")[0]
    assert "default-src 'none'" in csp
    assert "connect-src 'self'" in csp
    assert "frame-ancestors 'none'" in csp
    assert "unsafe-inline" not in csp
    assert "\r" not in html
    assert ' style="' not in html
