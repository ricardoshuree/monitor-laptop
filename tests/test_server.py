"""Monitoramento por trás da página (DET-01 RQ-1, RQ-3, RQ-4 e RQ-7).

Relógio e Reader falsos, banco em pasta temporária: nada espera 30 segundos de verdade nem toca em dados\\.
"""

from __future__ import annotations

import queue
import sqlite3
import threading
import time
from datetime import datetime

import pytest

from monitor import database
from monitor.reader import Reading, ReadError
from monitor.server import MonitorCore, MonitorService


class FakeClock:
    def __init__(self, start: float = 1000.0) -> None:
        self.now = start

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds


def make_reading(cpu: float = 25.0, memory: float = 70.0) -> Reading:
    return Reading(
        read_at=datetime.now().astimezone(),
        cpu_percent=cpu,
        memory_percent=memory,
        memory_used_mb=memory * 160.0,
        memory_total_mb=16000.0,
    )


class FakeReader:
    """Devolve leituras em sequência; um item Exception é levantado no lugar da leitura."""

    created = 0

    def __init__(self, script=None) -> None:
        FakeReader.created += 1
        self.script = list(script or [])
        self.calls = 0

    def read(self) -> Reading:
        self.calls += 1
        if self.script:
            item = self.script.pop(0)
            if isinstance(item, Exception):
                raise item
            return item
        return make_reading(cpu=10.0 + self.calls)


class ReaderFactory:
    """Fábrica de Readers falsos que guarda o último criado."""

    def __init__(self, script=None, fail_on_create: Exception | None = None) -> None:
        self.script = script
        self.fail_on_create = fail_on_create
        self.created: list[FakeReader] = []

    def __call__(self) -> FakeReader:
        if self.fail_on_create is not None:
            raise self.fail_on_create
        reader = FakeReader(self.script)
        self.script = None
        self.created.append(reader)
        return reader


def query(db_path, sql, params=()):
    conn = sqlite3.connect(db_path)
    try:
        return conn.execute(sql, params).fetchall()
    finally:
        conn.close()


@pytest.fixture
def db_path(tmp_path):
    return tmp_path / "dados" / "monitor.db"


def make_core(db_path, factory=None, clock=None, events=None, **kwargs):
    clock = clock or FakeClock()
    factory = factory or ReaderFactory()
    sink = events if events is not None else []
    core = MonitorCore.open(db_path, reader_factory=factory, clock=clock, publish=sink.append, **kwargs)
    return core, clock, factory, sink


# --- ligar -------------------------------------------------------------------------------------------------------


def test_opening_does_not_read(db_path):
    core, clock, factory, events = make_core(db_path)
    clock.advance(10)
    core.tick()
    assert factory.created == []
    assert query(db_path, "SELECT COUNT(*) FROM readings") == [(0,)]
    assert query(db_path, "SELECT COUNT(*) FROM sessions") == [(0,)]
    assert core.snapshot()["running"] is False
    assert events == []
    core.close()


def test_opening_closes_session_left_open_by_a_crash(db_path):
    conn = database.open_database(db_path)
    session_id = database.start_session(conn)
    conn.close()
    core, *_ = make_core(db_path)
    assert query(db_path, "SELECT stop_reason FROM sessions WHERE id = ?", (session_id,)) == [("interrupted",)]
    core.close()


# --- iniciar e parar -----------------------------------------------------------------------------------------------


def test_start_opens_session_and_reads_every_two_seconds(db_path):
    core, clock, factory, events = make_core(db_path)
    core.page_opened()
    state = core.start()
    assert state["running"] is True
    assert len(factory.created) == 1
    clock.advance(1.9)
    core.tick()
    assert query(db_path, "SELECT COUNT(*) FROM readings") == [(0,)]
    clock.advance(0.1)
    core.tick()
    clock.advance(2.0)
    core.tick()
    assert query(db_path, "SELECT COUNT(*) FROM readings") == [(2,)]
    assert [e["type"] for e in events].count("reading") == 2
    core.close()


def test_start_twice_opens_one_session(db_path):
    core, clock, factory, events = make_core(db_path)
    first = core.start()
    second = core.start()
    assert first["session_id"] == second["session_id"]
    assert len(factory.created) == 1
    assert query(db_path, "SELECT COUNT(*) FROM sessions") == [(1,)]
    core.close()


def test_stop_when_stopped_changes_nothing(db_path):
    core, clock, factory, events = make_core(db_path)
    state = core.stop()
    assert state["running"] is False
    assert state["error"] is None
    assert query(db_path, "SELECT COUNT(*) FROM sessions") == [(0,)]
    core.close()


def test_stop_closes_session_with_button(db_path):
    core, clock, factory, events = make_core(db_path)
    state = core.start()
    clock.advance(2)
    core.tick()
    core.stop()
    assert query(db_path, "SELECT stop_reason FROM sessions WHERE id = ?", (state["session_id"],)) == [("button",)]
    clock.advance(10)
    core.tick()
    assert query(db_path, "SELECT COUNT(*) FROM readings") == [(1,)]
    core.close()


def test_new_start_clears_readings_of_previous_session(db_path):
    core, clock, factory, events = make_core(db_path)
    core.start()
    clock.advance(2)
    core.tick()
    core.stop()
    assert len(core.snapshot()["readings"]) == 1
    core.start()
    assert core.snapshot()["readings"] == []
    core.close()


def test_reading_is_saved_before_it_is_announced(db_path):
    seen_in_db = []

    def publish(event):
        if event["type"] == "reading":
            seen_in_db.append(query(db_path, "SELECT COUNT(*) FROM readings")[0][0])

    clock = FakeClock()
    core = MonitorCore.open(db_path, reader_factory=ReaderFactory(), clock=clock, publish=publish)
    core.start()
    clock.advance(2)
    core.tick()
    clock.advance(2)
    core.tick()
    assert seen_in_db == [1, 2]
    core.close()


def test_return_from_suspension_reads_once_without_burst(db_path):
    core, clock, factory, events = make_core(db_path)
    core.page_opened()
    core.start()
    clock.advance(600)  # laptop suspenso por 10 minutos
    core.tick()
    core.tick()
    assert query(db_path, "SELECT COUNT(*) FROM readings") == [(1,)]
    clock.advance(1.9)
    core.tick()
    assert query(db_path, "SELECT COUNT(*) FROM readings") == [(1,)]
    clock.advance(0.1)
    core.tick()
    assert query(db_path, "SELECT COUNT(*) FROM readings") == [(2,)]
    core.close()


# --- os 30 segundos sem página -------------------------------------------------------------------------------------


def test_29_seconds_without_page_do_not_stop_and_30_stop(db_path):
    core, clock, factory, events = make_core(db_path)
    core.page_opened()
    state = core.start()
    core.page_closed()
    clock.advance(29)
    core.tick()
    assert core.snapshot()["running"] is True
    assert core.exit_requested is False
    clock.advance(1)
    core.tick()
    assert core.snapshot()["running"] is False
    assert core.exit_requested is True
    assert query(db_path, "SELECT stop_reason FROM sessions WHERE id = ?", (state["session_id"],)) == [
        ("page_closed",)
    ]
    core.close()


def test_no_page_ever_opened_ends_program_after_30_seconds(db_path):
    core, clock, factory, events = make_core(db_path)
    clock.advance(29.9)
    core.tick()
    assert core.exit_requested is False
    clock.advance(0.1)
    core.tick()
    assert core.exit_requested is True
    assert query(db_path, "SELECT COUNT(*) FROM sessions") == [(0,)]
    core.close()


def test_page_back_before_30_seconds_cancels_countdown(db_path):
    core, clock, factory, events = make_core(db_path)
    core.page_opened()
    core.start()
    core.page_closed()
    clock.advance(25)
    core.tick()
    core.page_opened()  # página recarregada
    clock.advance(60)
    core.tick()
    assert core.snapshot()["running"] is True
    assert core.exit_requested is False
    assert query(db_path, "SELECT COUNT(*) FROM sessions") == [(1,)]
    core.close()


def test_two_pages_one_closes_does_not_count(db_path):
    core, clock, factory, events = make_core(db_path)
    core.page_opened()
    core.page_opened()
    core.start()
    core.page_closed()
    clock.advance(40)
    core.tick()
    assert core.exit_requested is False
    assert core.snapshot()["running"] is True
    core.close()


def test_countdown_without_session_only_ends_program(db_path):
    core, clock, factory, events = make_core(db_path)
    core.page_opened()
    core.start()
    clock.advance(2)
    core.tick()
    core.stop()
    core.page_closed()
    clock.advance(30)
    core.tick()
    assert core.exit_requested is True
    assert query(db_path, "SELECT stop_reason FROM sessions") == [("button",)]
    core.close()


# --- falhas --------------------------------------------------------------------------------------------------------


def test_read_failure_stops_and_keeps_reason(db_path):
    factory = ReaderFactory(script=[make_reading(), ReadError("falha do psutil: sem acesso")])
    core, clock, _, events = make_core(db_path, factory=factory)
    core.page_opened()
    state = core.start()
    clock.advance(2)
    core.tick()
    clock.advance(2)
    core.tick()
    snap = core.snapshot()
    assert snap["running"] is False
    assert snap["error"] == {"kind": "read", "message": "falha do psutil: sem acesso"}
    assert query(db_path, "SELECT stop_reason FROM sessions WHERE id = ?", (state["session_id"],)) == [("error",)]
    assert query(db_path, "SELECT COUNT(*) FROM readings") == [(1,)]
    assert core.exit_requested is False
    assert events[-1]["type"] == "state"
    # o programa continua ligado e iniciar tenta de novo
    again = core.start()
    assert again["running"] is True
    assert again["error"] is None
    assert again["session_id"] != state["session_id"]
    core.close()


def test_read_failure_when_creating_reader(db_path):
    factory = ReaderFactory(fail_on_create=ReadError("falha do psutil na primeira leitura de CPU: x"))
    core, clock, _, events = make_core(db_path, factory=factory)
    state = core.start()
    assert state["running"] is False
    assert state["error"]["kind"] == "read"
    assert query(db_path, "SELECT COUNT(*) FROM sessions WHERE stopped_at IS NULL") == [(0,)]
    core.close()


def test_storage_failure_stops_and_keeps_reason(db_path):
    impossible = Reading(
        read_at=datetime.now().astimezone(),
        cpu_percent=150.0,
        memory_percent=50.0,
        memory_used_mb=1.0,
        memory_total_mb=2.0,
    )
    factory = ReaderFactory(script=[impossible])
    core, clock, _, events = make_core(db_path, factory=factory)
    state = core.start()
    clock.advance(2)
    core.tick()
    snap = core.snapshot()
    assert snap["running"] is False
    assert snap["error"]["kind"] == "storage"
    assert "cpu_percent" in snap["error"]["message"]
    assert snap["readings"] == []
    assert [e for e in events if e["type"] == "reading"] == []
    assert query(db_path, "SELECT stop_reason FROM sessions WHERE id = ?", (state["session_id"],)) == [("error",)]
    core.close()


def test_start_after_failure_that_left_session_open(db_path):
    core, clock, factory, events = make_core(db_path, timeout=0.1)
    first = core.start()
    locker = sqlite3.connect(db_path, timeout=0.1, isolation_level=None)
    locker.execute("BEGIN IMMEDIATE")
    clock.advance(2)
    core.tick()  # gravar falha (banco travado) e fechar a sessão também falha
    snap = core.snapshot()
    assert snap["running"] is False
    assert snap["error"]["kind"] == "storage"
    assert "locked" in snap["error"]["message"]
    locker.execute("ROLLBACK")
    locker.close()
    assert query(db_path, "SELECT stopped_at FROM sessions WHERE id = ?", (first["session_id"],)) == [(None,)]
    second = core.start()
    assert second["running"] is True
    assert query(db_path, "SELECT stop_reason FROM sessions WHERE id = ?", (first["session_id"],)) == [
        ("interrupted",)
    ]
    assert query(db_path, "SELECT COUNT(*) FROM sessions WHERE stopped_at IS NULL") == [(1,)]
    core.close()


def test_snapshot_is_plain_json_data(db_path):
    import json

    core, clock, factory, events = make_core(db_path)
    core.start()
    clock.advance(2)
    core.tick()
    text = json.dumps(core.snapshot())
    assert '"cpu_percent"' in text
    core.close()


# --- a thread que grava --------------------------------------------------------------------------------------------


def test_service_thread_reads_and_announces(db_path):
    factory = ReaderFactory()
    service = MonitorService(db_path, reader_factory=factory, interval=0.05, grace=5.0)
    service.start()
    try:
        events, snap = service.subscribe()
        assert snap["running"] is False
        state = service.request_start()
        assert state["running"] is True
        assert service.request_start()["session_id"] == state["session_id"]
        got = []
        deadline = time.monotonic() + 5
        while len([e for e in got if e["type"] == "reading"]) < 3 and time.monotonic() < deadline:
            try:
                got.append(events.get(timeout=0.5))
            except queue.Empty:
                pass
        assert len([e for e in got if e["type"] == "reading"]) >= 3
        stopped = service.request_stop()
        assert stopped["running"] is False
        service.unsubscribe(events)
    finally:
        service.shutdown()
    assert query(db_path, "SELECT stop_reason FROM sessions") == [("button",)]
    assert threading.current_thread() is threading.main_thread()


def test_service_ends_after_grace_without_page(db_path):
    service = MonitorService(db_path, reader_factory=ReaderFactory(), interval=0.05, grace=0.3)
    service.start()
    events, _ = service.subscribe()
    service.request_start()
    service.unsubscribe(events)
    assert service.wait_until_exit(timeout=5) is True
    assert query(db_path, "SELECT stop_reason FROM sessions") == [("page_closed",)]
    assert service.request_start() is None


def test_service_new_subscriber_gets_session_readings(db_path):
    service = MonitorService(db_path, reader_factory=ReaderFactory(), interval=0.05, grace=5.0)
    service.start()
    try:
        first, _ = service.subscribe()
        service.request_start()
        time.sleep(0.4)
        second, snap = service.subscribe()
        assert snap["running"] is True
        assert len(snap["readings"]) >= 2
        service.unsubscribe(first)
        service.unsubscribe(second)
    finally:
        service.shutdown()


def test_service_start_fails_if_database_cannot_open(tmp_path):
    not_a_dir = tmp_path / "arquivo"
    not_a_dir.write_text("x")
    service = MonitorService(not_a_dir / "monitor.db", reader_factory=ReaderFactory())
    with pytest.raises(database.StorageError):
        service.start()


# --- a partida por python -m monitor.server (os três casos da porta) -----------------------------------------------


def free_port() -> int:
    with __import__("socket").socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


class FakeBrowser:
    """Navegador falso: guarda o endereço e confere, na hora, que a porta já responde."""

    def __init__(self) -> None:
        self.opened: list[str] = []
        self.answered: list[dict | None] = []

    def __call__(self, url: str) -> bool:
        import http.client
        import json
        from urllib.parse import urlsplit

        self.opened.append(url)
        parts = urlsplit(url)
        try:
            conn = http.client.HTTPConnection(parts.hostname, parts.port, timeout=5)
            conn.request("GET", "/state")
            self.answered.append(json.loads(conn.getresponse().read()))
            conn.close()
        except OSError:
            self.answered.append(None)
        return True


def test_main_with_free_port_opens_browser_after_listening(tmp_path):
    from monitor import server as server_module

    port = free_port()
    db_path = tmp_path / "dados" / "monitor.db"
    browser = FakeBrowser()
    lines: list[str] = []
    factory = ReaderFactory()
    code = server_module.main(
        port=port, db_path=db_path, browser=browser, reader_factory=factory, grace=0.5, out=lines.append
    )
    assert code == 0
    assert browser.opened == [f"http://127.0.0.1:{port}"]
    assert browser.answered[0]["app"] == server_module.APP_NAME
    assert browser.answered[0]["state"]["running"] is False
    assert factory.created == []  # ligar não lê
    text = "\n".join(lines)
    assert "ligado" in text
    assert "fechar esta janela encerra o programa" in text.lower()
    assert db_path.exists()


def test_main_with_port_of_own_monitor_only_opens_page(tmp_path):
    from monitor import server as server_module

    running_db = tmp_path / "primeiro" / "monitor.db"
    service = MonitorService(running_db, reader_factory=ReaderFactory(), interval=0.05, grace=30.0)
    service.start()
    httpd = server_module.make_server(service, "127.0.0.1", 0)
    port = httpd.server_address[1]
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        second_db = tmp_path / "segundo" / "monitor.db"
        browser = FakeBrowser()
        lines: list[str] = []
        code = server_module.main(port=port, db_path=second_db, browser=browser, out=lines.append)
        assert code == 0
        assert browser.opened == [f"http://127.0.0.1:{port}"]
        assert not second_db.parent.exists()  # o segundo não abre banco nem fecha a sessão do primeiro
        assert "já está ligado" in "\n".join(lines)
    finally:
        httpd.shutdown()
        httpd.server_close()
        service.shutdown()


def test_main_with_port_of_other_program_warns_and_fails(tmp_path):
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

    from monitor import server as server_module

    class Other(BaseHTTPRequestHandler):
        def do_GET(self):
            body = b"outro programa"
            self.send_response(200)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    other = ThreadingHTTPServer(("127.0.0.1", 0), Other)
    other.allow_reuse_address = False
    port = other.server_address[1]
    thread = threading.Thread(target=other.serve_forever, daemon=True)
    thread.start()
    try:
        db_path = tmp_path / "dados" / "monitor.db"
        browser = FakeBrowser()
        lines: list[str] = []
        code = server_module.main(port=port, db_path=db_path, browser=browser, out=lines.append)
        assert code == 1
        assert browser.opened == []
        assert not db_path.parent.exists()
        assert str(port) in "\n".join(lines)
        assert "outro programa" in "\n".join(lines)
    finally:
        other.shutdown()
        other.server_close()


def test_main_when_database_cannot_open_fails_with_reason(tmp_path):
    from monitor import server as server_module

    not_a_dir = tmp_path / "arquivo"
    not_a_dir.write_text("x")
    browser = FakeBrowser()
    lines: list[str] = []
    code = server_module.main(
        port=free_port(), db_path=not_a_dir / "monitor.db", browser=browser, out=lines.append
    )
    assert code == 1
    assert browser.opened == []
    assert "banco" in "\n".join(lines)
