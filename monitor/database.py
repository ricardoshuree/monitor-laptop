"""Banco SQLite do monitor: sessões e leituras (DET-01 RQ-3, RQ-7 e §5.4).

Importar este módulo não cria pasta nem banco: só open_database cria.
Cada gravação só termina depois do commit no banco. Falha do SQLite vira StorageError com o motivo original.
Banco que já existe nunca é recriado nem apagado.

Uso com várias threads: uma conexão do sqlite3 só serve à thread que a criou. Cada thread abre a sua conexão com
open_database (ou uma thread só faz todas as gravações). As gravações usam BEGIN IMMEDIATE, então duas conexões não
abrem duas sessões ao mesmo tempo.
"""

from __future__ import annotations

import math
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

from monitor.reader import Reading

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = PROJECT_ROOT / "dados" / "monitor.db"
STOP_REASONS = ("button", "page_closed", "error", "interrupted")
DEFAULT_TIMEOUT_SECONDS = 5.0

_SCHEMA = """
CREATE TABLE IF NOT EXISTS sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    started_at TEXT NOT NULL,
    stopped_at TEXT,
    stop_reason TEXT CHECK (stop_reason IS NULL OR stop_reason IN ('button', 'page_closed', 'error', 'interrupted'))
);
CREATE TABLE IF NOT EXISTS readings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id INTEGER NOT NULL REFERENCES sessions(id),
    read_at TEXT NOT NULL,
    cpu_percent REAL NOT NULL,
    memory_percent REAL NOT NULL,
    memory_used_mb REAL NOT NULL,
    memory_total_mb REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS readings_session_id ON readings(session_id);
"""


class StorageError(Exception):
    """A gravação ou a consulta no banco falhou ou foi recusada; a mensagem traz o motivo."""


def _now() -> datetime:
    return datetime.now().astimezone()


def _timestamp(name: str, value: datetime | None) -> str:
    """Hora em texto ISO com o fuso; recusa hora sem fuso."""
    if value is None:
        value = _now()
    if not isinstance(value, datetime):
        raise StorageError(f"{name} precisa ser datetime: {value!r}")
    if value.tzinfo is None or value.utcoffset() is None:
        raise StorageError(f"{name} sem fuso horário: {value.isoformat()}")
    return value.isoformat()


def _check_reading(reading: Reading) -> None:
    if not isinstance(reading, Reading):
        raise StorageError(f"leitura precisa ser um Reading: {type(reading).__name__}")
    values = {
        "cpu_percent": reading.cpu_percent,
        "memory_percent": reading.memory_percent,
        "memory_used_mb": reading.memory_used_mb,
        "memory_total_mb": reading.memory_total_mb,
    }
    for name, value in values.items():
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            raise StorageError(f"{name} não é um número finito: {value!r}")
    for name in ("cpu_percent", "memory_percent"):
        if not 0.0 <= values[name] <= 100.0:
            raise StorageError(f"{name} fora de 0 a 100: {values[name]}")
    if values["memory_total_mb"] <= 0:
        raise StorageError(f"memory_total_mb precisa ser maior que zero: {values['memory_total_mb']}")
    if not 0.0 <= values["memory_used_mb"] <= values["memory_total_mb"]:
        raise StorageError(
            f"memory_used_mb ({values['memory_used_mb']}) fora de 0 até a total ({values['memory_total_mb']})"
        )


@contextmanager
def _write(conn: sqlite3.Connection, action: str):
    """Transação de escrita: BEGIN IMMEDIATE, COMMIT no fim, ROLLBACK em qualquer erro."""
    try:
        conn.execute("BEGIN IMMEDIATE")
    except sqlite3.Error as exc:
        raise StorageError(f"{action}: falha do SQLite: {exc}") from exc
    try:
        yield
        conn.execute("COMMIT")
    except BaseException as exc:
        try:
            conn.execute("ROLLBACK")
        except sqlite3.Error:
            pass
        if isinstance(exc, sqlite3.Error):
            raise StorageError(f"{action}: falha do SQLite: {exc}") from exc
        raise


def _open_session(conn: sqlite3.Connection, session_id: int) -> None:
    """Recusa sessão inexistente ou já fechada (dentro de uma transação)."""
    row = conn.execute("SELECT stopped_at FROM sessions WHERE id = ?", (session_id,)).fetchone()
    if row is None:
        raise StorageError(f"sessão {session_id} não existe")
    if row[0] is not None:
        raise StorageError(f"sessão {session_id} já está fechada (desde {row[0]})")


def open_database(path: str | Path | None = None, timeout: float = DEFAULT_TIMEOUT_SECONDS) -> sqlite3.Connection:
    """Abre o banco (padrão: dados\\monitor.db na raiz do projeto), criando a pasta e as tabelas que faltarem.

    Não fecha sessões interrompidas: isso é close_interrupted_sessions, chamada à parte.
    """
    db_path = Path(path) if path is not None else DEFAULT_DB_PATH
    try:
        db_path.parent.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise StorageError(f"não foi possível criar a pasta {db_path.parent}: {exc}") from exc
    conn = None
    try:
        conn = sqlite3.connect(db_path, timeout=timeout, isolation_level=None)
        conn.execute("PRAGMA foreign_keys = ON")
        conn.executescript(_SCHEMA)
    except sqlite3.Error as exc:
        if conn is not None:
            conn.close()
        raise StorageError(f"não foi possível abrir o banco {db_path}: {exc}") from exc
    return conn


def start_session(conn: sqlite3.Connection, started_at: datetime | None = None) -> int:
    """Abre uma sessão e devolve o id; recusa se já houver sessão aberta."""
    started = _timestamp("started_at", started_at)
    with _write(conn, "abrir sessão"):
        row = conn.execute("SELECT id FROM sessions WHERE stopped_at IS NULL ORDER BY id LIMIT 1").fetchone()
        if row is not None:
            raise StorageError(f"já existe sessão aberta: {row[0]}")
        cursor = conn.execute("INSERT INTO sessions (started_at) VALUES (?)", (started,))
        session_id = cursor.lastrowid
    return session_id


def save_reading(conn: sqlite3.Connection, session_id: int, reading: Reading) -> int:
    """Grava a leitura na sessão aberta e devolve o id; só termina depois do commit."""
    _check_reading(reading)
    read_at = _timestamp("read_at", reading.read_at)
    with _write(conn, "gravar leitura"):
        _open_session(conn, session_id)
        cursor = conn.execute(
            "INSERT INTO readings (session_id, read_at, cpu_percent, memory_percent, memory_used_mb, memory_total_mb)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (
                session_id,
                read_at,
                float(reading.cpu_percent),
                float(reading.memory_percent),
                float(reading.memory_used_mb),
                float(reading.memory_total_mb),
            ),
        )
        reading_id = cursor.lastrowid
    return reading_id


def stop_session(
    conn: sqlite3.Connection, session_id: int, reason: str, stopped_at: datetime | None = None
) -> None:
    """Fecha a sessão aberta com o motivo (button, page_closed, error ou interrupted)."""
    if not isinstance(reason, str) or reason not in STOP_REASONS:
        raise StorageError(f"stop_reason inválido: {reason!r} (aceitos: {', '.join(STOP_REASONS)})")
    stopped = _timestamp("stopped_at", stopped_at)
    with _write(conn, "fechar sessão"):
        _open_session(conn, session_id)
        conn.execute(
            "UPDATE sessions SET stopped_at = ?, stop_reason = ? WHERE id = ?", (stopped, reason, session_id)
        )


def close_interrupted_sessions(conn: sqlite3.Connection) -> list[int]:
    """Fecha como interrupted as sessões sem fim, com a hora da última leitura (sem leitura, a do início).

    Devolve os ids fechados. A última leitura é a última gravada (maior id), não a maior hora em texto.
    """
    closed = []
    with _write(conn, "fechar sessões interrompidas"):
        rows = conn.execute("SELECT id, started_at FROM sessions WHERE stopped_at IS NULL ORDER BY id").fetchall()
        for session_id, started_at in rows:
            last = conn.execute(
                "SELECT read_at FROM readings WHERE session_id = ? ORDER BY id DESC LIMIT 1", (session_id,)
            ).fetchone()
            stopped = last[0] if last is not None else started_at
            conn.execute(
                "UPDATE sessions SET stopped_at = ?, stop_reason = 'interrupted' WHERE id = ?",
                (stopped, session_id),
            )
            closed.append(session_id)
    return closed
