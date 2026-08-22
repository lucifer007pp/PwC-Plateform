"""
conftest.py
-----------
Shared pytest fixtures. Each test gets a fresh, isolated temp-file SQLite
database (via monkeypatching app.database.DB_PATH and get_connection's
default), so tests never touch or pollute the real data/pwc_platform.db.
"""

import sqlite3
from contextlib import contextmanager
from pathlib import Path

import pytest

from app import database as db_module


@pytest.fixture()
def temp_db(tmp_path, monkeypatch):
    """Provide a fresh SQLite DB file per test and patch the app to use it."""
    test_db_path = tmp_path / "test_pwc_platform.db"

    monkeypatch.setattr(db_module, "DB_PATH", test_db_path)

    @contextmanager
    def _get_connection(db_path: Path = test_db_path):
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        try:
            yield conn
            conn.commit()
        except sqlite3.Error:
            conn.rollback()
            raise
        finally:
            conn.close()

    monkeypatch.setattr(db_module, "get_connection", _get_connection)

    # Also patch the already-imported references inside each service module,
    # since they did `from app.database import get_connection` (name binding
    # happens at import time).
    from app.services import (
        billing_service,
        client_service,
        consultant_service,
        engagement_service,
        reporting_service,
        risk_analytics,
    )

    for mod in (billing_service, client_service, consultant_service,
                engagement_service, reporting_service, risk_analytics):
        monkeypatch.setattr(mod, "get_connection", _get_connection)

    db_module.init_db(test_db_path)
    return test_db_path
