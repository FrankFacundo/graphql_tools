"""SQLite connection helpers for the bank GraphQL backend."""
from __future__ import annotations

import os
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = Path(os.environ.get("DB_PATH", BASE_DIR / "data" / "bank.db"))
SCHEMA_PATH = BASE_DIR / "schema.sql"

_conn: sqlite3.Connection | None = None


def connect(path: Path | str = DB_PATH) -> sqlite3.Connection:
    """Open a new connection with row access by column name and FKs enforced."""
    conn = sqlite3.connect(str(path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def get_conn() -> sqlite3.Connection:
    """Return a shared process-wide connection (lazily opened)."""
    global _conn
    if _conn is None:
        if not DB_PATH.exists():
            raise FileNotFoundError(
                f"Database not found at {DB_PATH}. Run `python -m backend.seed` first."
            )
        _conn = connect(DB_PATH)
        _conn.execute("PRAGMA journal_mode = WAL")
    return _conn


def query(sql: str, params: tuple = ()) -> list[sqlite3.Row]:
    return get_conn().execute(sql, params).fetchall()


def query_one(sql: str, params: tuple = ()) -> sqlite3.Row | None:
    return get_conn().execute(sql, params).fetchone()
