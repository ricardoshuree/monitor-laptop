"""Banco SQLite com sessões e leituras (DET-01 RQ-3, RQ-7 e §5.4).

Todos os testes usam pasta temporária, nunca o banco de verdade em dados\\monitor.db.
"""

import importlib
import sqlite3
import sys
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from monitor import database
from monitor.database import (
    StorageError,
    close_interrupted_sessions,
    open_database,
    save_reading,
    start_session,
    stop_session,
)
from monitor.reader import Reading

PROJECT_ROOT = Path(__file__).resolve().parent.parent
T0 = datetime(2026, 12, 25, 15, 0, 0).astimezone()


def make_reading(seconds=0, cpu=10.0):
    return Reading(
        read_at=T0 + timedelta(seconds=seconds),
        cpu_percent=cpu,
        memory_percent=50.0,
        memory_used_mb=4000.0,
        memory_total_mb=8000.0,
    )


@pytest.fixture
def db_path(tmp_path):
    return tmp_path / "dados" / "monitor.db"


@pytest.fixture
def conn(db_path):
    connection = open_database(db_path)
    yield connection
    connection.close()


def session_row(path, session_id):
    with sqlite3.connect(path) as other:
        return other.execute(
            "SELECT started_at, stopped_at, stop_reason FROM sessions WHERE id = ?", (session_id,)
        ).fetchone()


def test_open_database_creates_folder_and_tables(db_path):
    assert not db_path.parent.exists()
    connection = open_database(db_path)
    connection.close()
    assert db_path.is_file()
    with sqlite3.connect(db_path) as other:
        tables = {row[0] for row in other.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
        sessions_cols = [row[1] for row in other.execute("PRAGMA table_info(sessions)")]
        readings_cols = [row[1] for row in other.execute("PRAGMA table_info(readings)")]
    assert {"sessions", "readings"} <= tables
    assert sessions_cols == ["id", "started_at", "stopped_at", "stop_reason"]
    assert readings_cols == [
        "id",
        "session_id",
        "read_at",
        "cpu_percent",
        "memory_percent",
        "memory_used_mb",
        "memory_total_mb",
    ]


def test_default_path_is_under_project_root_not_current_folder(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert database.DEFAULT_DB_PATH == PROJECT_ROOT / "dados" / "monitor.db"
    assert database.DEFAULT_DB_PATH.is_absolute()


def test_importing_module_does_not_create_dados_folder(monkeypatch):
    dados = PROJECT_ROOT / "dados"
    existed_before = dados.exists()
    mkdir_calls = []
    original_mkdir = Path.mkdir

    def spy_mkdir(self, *args, **kwargs):
        mkdir_calls.append(self)
        return original_mkdir(self, *args, **kwargs)

    monkeypatch.setattr(Path, "mkdir", spy_mkdir)
    monkeypatch.delitem(sys.modules, "monitor.database", raising=False)
    importlib.import_module("monitor.database")
    assert mkdir_calls == [], "importar monitor.database não pode criar pasta"
    assert dados.exists() == existed_before


def test_saved_reading_is_visible_from_another_connection(conn, db_path):
    session_id = start_session(conn, started_at=T0)
    reading_id = save_reading(conn, session_id, make_reading(2, cpu=33.3))
    with sqlite3.connect(db_path) as other:
        row = other.execute(
            "SELECT session_id, read_at, cpu_percent, memory_percent, memory_used_mb, memory_total_mb "
            "FROM readings WHERE id = ?",
            (reading_id,),
        ).fetchone()
    assert row == (session_id, (T0 + timedelta(seconds=2)).isoformat(), 33.3, 50.0, 4000.0, 8000.0)
    assert datetime.fromisoformat(row[1]).utcoffset() is not None, "a hora gravada leva o fuso"


def test_reopening_database_keeps_data(db_path):
    first = open_database(db_path)
    session_id = start_session(first, started_at=T0)
    save_reading(first, session_id, make_reading(2))
    stop_session(first, session_id, "button", stopped_at=T0 + timedelta(seconds=4))
    first.close()

    second = open_database(db_path)
    try:
        count = second.execute("SELECT COUNT(*) FROM readings").fetchone()[0]
    finally:
        second.close()
    assert count == 1
    assert session_row(db_path, session_id) == (
        T0.isoformat(),
        (T0 + timedelta(seconds=4)).isoformat(),
        "button",
    )


def test_existing_file_that_is_not_a_database_is_never_overwritten(tmp_path):
    path = tmp_path / "monitor.db"
    path.write_bytes(b"isto nao e um banco sqlite, e precisa ficar como esta" * 10)
    before = path.read_bytes()
    with pytest.raises(StorageError):
        open_database(path)
    assert path.read_bytes() == before


def test_write_that_fails_becomes_storage_error_and_saves_nothing(db_path):
    conn = open_database(db_path, timeout=0.1)
    session_id = start_session(conn, started_at=T0)
    locker = sqlite3.connect(db_path, isolation_level=None)
    locker.execute("BEGIN EXCLUSIVE")
    try:
        with pytest.raises(StorageError, match="locked"):
            save_reading(conn, session_id, make_reading(2))
    finally:
        locker.execute("ROLLBACK")
        locker.close()
    assert conn.execute("SELECT COUNT(*) FROM readings").fetchone()[0] == 0
    save_reading(conn, session_id, make_reading(4))
    assert conn.execute("SELECT COUNT(*) FROM readings").fetchone()[0] == 1
    conn.close()


def test_closed_connection_becomes_storage_error(db_path):
    conn = open_database(db_path)
    conn.close()
    with pytest.raises(StorageError):
        start_session(conn, started_at=T0)


def test_second_open_session_is_refused(conn):
    first = start_session(conn, started_at=T0)
    with pytest.raises(StorageError, match="aberta"):
        start_session(conn, started_at=T0 + timedelta(seconds=1))
    stop_session(conn, first, "button", stopped_at=T0 + timedelta(seconds=2))
    second = start_session(conn, started_at=T0 + timedelta(seconds=3))
    assert second != first


@pytest.mark.parametrize("reason", ["button", "page_closed", "error", "interrupted"])
def test_valid_stop_reasons_are_accepted(conn, db_path, reason):
    session_id = start_session(conn, started_at=T0)
    stop_session(conn, session_id, reason, stopped_at=T0 + timedelta(seconds=1))
    assert session_row(db_path, session_id)[2] == reason


@pytest.mark.parametrize("reason", ["", "botão", "BUTTON", "closed", None, 1])
def test_invalid_stop_reason_is_refused(conn, db_path, reason):
    session_id = start_session(conn, started_at=T0)
    with pytest.raises(StorageError, match="stop_reason"):
        stop_session(conn, session_id, reason)
    assert session_row(db_path, session_id)[1:] == (None, None)


def test_save_reading_refuses_missing_or_closed_session(conn):
    with pytest.raises(StorageError, match="não existe"):
        save_reading(conn, 999, make_reading())
    session_id = start_session(conn, started_at=T0)
    stop_session(conn, session_id, "button", stopped_at=T0 + timedelta(seconds=1))
    with pytest.raises(StorageError, match="fechada"):
        save_reading(conn, session_id, make_reading(2))
    assert conn.execute("SELECT COUNT(*) FROM readings").fetchone()[0] == 0


def test_stop_session_refuses_missing_or_closed_session(conn):
    with pytest.raises(StorageError, match="não existe"):
        stop_session(conn, 999, "button")
    session_id = start_session(conn, started_at=T0)
    stop_session(conn, session_id, "button", stopped_at=T0 + timedelta(seconds=1))
    with pytest.raises(StorageError, match="fechada"):
        stop_session(conn, session_id, "error")


def test_naive_datetime_is_refused(conn):
    with pytest.raises(StorageError, match="fuso"):
        start_session(conn, started_at=datetime(2026, 12, 25, 15, 0, 0))
    session_id = start_session(conn, started_at=T0)
    naive = Reading(datetime(2026, 12, 25, 15, 0, 2), 10.0, 50.0, 4000.0, 8000.0)
    with pytest.raises(StorageError, match="fuso"):
        save_reading(conn, session_id, naive)


@pytest.mark.parametrize(
    "fields",
    [
        {"cpu_percent": 101.0},
        {"memory_percent": -1.0},
        {"memory_used_mb": 9000.0},
        {"memory_total_mb": 0.0},
        {"cpu_percent": float("nan")},
    ],
)
def test_impossible_reading_is_refused(conn, fields):
    session_id = start_session(conn, started_at=T0)
    values = dict(
        read_at=T0, cpu_percent=10.0, memory_percent=50.0, memory_used_mb=4000.0, memory_total_mb=8000.0
    )
    values.update(fields)
    with pytest.raises(StorageError):
        save_reading(conn, session_id, Reading(**values))
    assert conn.execute("SELECT COUNT(*) FROM readings").fetchone()[0] == 0


def test_save_reading_refuses_object_that_is_not_a_reading(conn):
    session_id = start_session(conn, started_at=T0)
    with pytest.raises(StorageError, match="Reading"):
        save_reading(conn, session_id, {"cpu_percent": 10.0})


def test_interrupted_session_with_readings_closes_at_last_reading(db_path):
    first = open_database(db_path)
    session_id = start_session(first, started_at=T0)
    save_reading(first, session_id, make_reading(2))
    save_reading(first, session_id, make_reading(4))
    first.close()  # programa caiu sem stop_session

    second = open_database(db_path)
    assert session_row(db_path, session_id)[1:] == (None, None), "open_database não fecha sessões sozinho"
    closed = close_interrupted_sessions(second)
    second.close()
    assert closed == [session_id]
    assert session_row(db_path, session_id)[1:] == ((T0 + timedelta(seconds=4)).isoformat(), "interrupted")


def test_interrupted_session_without_readings_closes_at_start(conn, db_path):
    session_id = start_session(conn, started_at=T0)
    assert close_interrupted_sessions(conn) == [session_id]
    assert session_row(db_path, session_id)[1:] == (T0.isoformat(), "interrupted")
    assert close_interrupted_sessions(conn) == [], "sem sessão aberta, nada muda"


def test_close_interrupted_sessions_does_not_touch_closed_sessions(conn, db_path):
    session_id = start_session(conn, started_at=T0)
    stop_session(conn, session_id, "page_closed", stopped_at=T0 + timedelta(seconds=9))
    assert close_interrupted_sessions(conn) == []
    assert session_row(db_path, session_id)[1:] == ((T0 + timedelta(seconds=9)).isoformat(), "page_closed")
