"""Database connection and schema.

SQLite keeps the project zero-setup: the database is a single file that
the seed script can rebuild at any time. The SQL is plain enough to move
to PostgreSQL later without rewriting the queries.
"""
import os
import sqlite3
from pathlib import Path

DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "data" / "ops.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS orders (
    id                INTEGER PRIMARY KEY,
    city              TEXT    NOT NULL,
    created_at        TEXT    NOT NULL,  -- ISO timestamp, e.g. 2026-11-03T12:41:00
    promised_minutes  INTEGER NOT NULL,  -- delivery time promised to the customer
    delivered_minutes INTEGER NOT NULL,  -- actual delivery time
    courier_count     INTEGER NOT NULL,  -- 1, or 2 when a second courier was sent
    weight_kg         REAL    NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_orders_city_time ON orders (city, created_at);
"""


def db_path() -> Path:
    """The database file, overridable with OPS_DB_PATH (tests use this)."""
    return Path(os.environ.get("OPS_DB_PATH", DEFAULT_DB_PATH))


def connect() -> sqlite3.Connection:
    path = db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row  # rows behave like dicts: row["city"]
    return conn


def init_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(SCHEMA)
    conn.commit()
