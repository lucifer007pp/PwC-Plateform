"""
database.py
-----------
SQLite connection management and schema initialization.

Design notes:
  * Uses a simple connection-per-call pattern via `get_connection()`
    (context manager) — fine for a CLI/single-process app like this.
  * `init_db()` creates all tables with IF NOT EXISTS, so re-running the
    app never destroys existing data, and is safe to call at every startup.
  * Foreign keys are enforced (PRAGMA foreign_keys = ON) so referential
    integrity bugs surface immediately instead of silently corrupting data.
"""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from app.exceptions import DatabaseError
from app.logger_config import get_logger

logger = get_logger(__name__)

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = DATA_DIR / "pwc_platform.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS clients (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    industry TEXT NOT NULL,
    contact_email TEXT NOT NULL,
    country TEXT DEFAULT 'N/A',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS consultants (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    role TEXT NOT NULL,
    department TEXT NOT NULL,
    hourly_rate REAL NOT NULL CHECK (hourly_rate >= 0),
    email TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS engagements (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    client_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    engagement_type TEXT NOT NULL,
    status TEXT NOT NULL,
    start_date TEXT NOT NULL,
    end_date TEXT,
    budget REAL NOT NULL CHECK (budget >= 0),
    lead_consultant_id INTEGER,
    FOREIGN KEY (client_id) REFERENCES clients(id) ON DELETE CASCADE,
    FOREIGN KEY (lead_consultant_id) REFERENCES consultants(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS time_entries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    engagement_id INTEGER NOT NULL,
    consultant_id INTEGER NOT NULL,
    work_date TEXT NOT NULL,
    hours REAL NOT NULL CHECK (hours > 0),
    billable INTEGER NOT NULL DEFAULT 1,
    description TEXT DEFAULT '',
    FOREIGN KEY (engagement_id) REFERENCES engagements(id) ON DELETE CASCADE,
    FOREIGN KEY (consultant_id) REFERENCES consultants(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS invoices (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    engagement_id INTEGER NOT NULL,
    issue_date TEXT NOT NULL,
    amount REAL NOT NULL CHECK (amount >= 0),
    status TEXT NOT NULL,
    due_date TEXT,
    FOREIGN KEY (engagement_id) REFERENCES engagements(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS risk_assessments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    engagement_id INTEGER NOT NULL,
    assessed_on TEXT NOT NULL,
    risk_score REAL NOT NULL CHECK (risk_score >= 0 AND risk_score <= 100),
    risk_level TEXT NOT NULL,
    notes TEXT DEFAULT '',
    FOREIGN KEY (engagement_id) REFERENCES engagements(id) ON DELETE CASCADE
);
"""


def init_db(db_path: Path = DB_PATH) -> None:
    """Create all tables if they don't already exist."""
    logger.debug("Initializing database schema at %s", db_path)
    try:
        with sqlite3.connect(db_path) as conn:
            conn.execute("PRAGMA foreign_keys = ON;")
            conn.executescript(SCHEMA)
            conn.commit()
        logger.info("Database schema ready at %s", db_path)
    except sqlite3.Error as exc:
        logger.exception("Failed to initialize database schema")
        raise DatabaseError(f"Could not initialize database: {exc}") from exc


@contextmanager
def get_connection(db_path: Path = DB_PATH) -> Iterator[sqlite3.Connection]:
    """
    Context manager yielding a sqlite3 connection with row factory set to
    sqlite3.Row (so results can be accessed like dicts), foreign keys
    enabled, and automatic commit/rollback + logging of failures.
    """
    logger.debug("Opening DB connection: %s", db_path)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    try:
        yield conn
        conn.commit()
        logger.debug("DB transaction committed")
    except sqlite3.Error as exc:
        conn.rollback()
        logger.exception("DB transaction failed, rolled back")
        raise DatabaseError(str(exc)) from exc
    finally:
        conn.close()
        logger.debug("DB connection closed")


def reset_db(db_path: Path = DB_PATH) -> None:
    """Drop and recreate all tables. Used mainly by tests / demo seeding."""
    logger.warning("Resetting database at %s (all data will be lost)", db_path)
    tables = [
        "risk_assessments",
        "invoices",
        "time_entries",
        "engagements",
        "consultants",
        "clients",
    ]
    with sqlite3.connect(db_path) as conn:
        conn.execute("PRAGMA foreign_keys = OFF;")
        for table in tables:
            conn.execute(f"DROP TABLE IF EXISTS {table};")
        conn.commit()
    init_db(db_path)
    logger.info("Database reset complete")
