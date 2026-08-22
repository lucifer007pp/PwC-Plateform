"""
client_service.py
------------------
Business logic for managing Clients (the organizations the firm serves).
"""

from __future__ import annotations

import re
import sqlite3
from datetime import datetime, timezone
from typing import List, Optional

from app.database import get_connection
from app.exceptions import DuplicateRecordError, NotFoundError, ValidationError
from app.logger_config import get_logger
from app.models.entities import Client

logger = get_logger(__name__)

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _validate_client(name: str, industry: str, contact_email: str) -> None:
    logger.debug("Validating client input: name=%r industry=%r email=%r", name, industry, contact_email)
    if not name or not name.strip():
        raise ValidationError("Client name cannot be empty.")
    if not industry or not industry.strip():
        raise ValidationError("Client industry cannot be empty.")
    if not EMAIL_RE.match(contact_email or ""):
        raise ValidationError(f"Invalid contact email: {contact_email!r}")


def create_client(name: str, industry: str, contact_email: str, country: str = "N/A") -> Client:
    """Create and persist a new client. Raises ValidationError / DuplicateRecordError."""
    logger.debug("create_client called with name=%s", name)
    _validate_client(name, industry, contact_email)

    created_at = datetime.now(timezone.utc).isoformat()
    try:
        with get_connection() as conn:
            cur = conn.execute(
                "INSERT INTO clients (name, industry, contact_email, country, created_at) "
                "VALUES (?, ?, ?, ?, ?)",
                (name.strip(), industry.strip(), contact_email.strip(), country.strip(), created_at),
            )
            client_id = cur.lastrowid
        logger.info("Client created: id=%s name=%s", client_id, name)
        return Client(id=client_id, name=name, industry=industry, contact_email=contact_email,
                       country=country, created_at=created_at)
    except sqlite3.IntegrityError as exc:
        logger.warning("Duplicate client rejected: name=%s (%s)", name, exc)
        raise DuplicateRecordError(f"A client named '{name}' already exists.") from exc


def get_client(client_id: int) -> Client:
    logger.debug("get_client called with client_id=%s", client_id)
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM clients WHERE id = ?", (client_id,)).fetchone()
    if row is None:
        logger.warning("Client not found: id=%s", client_id)
        raise NotFoundError(f"No client with id={client_id}")
    return Client(**dict(row))


def list_clients() -> List[Client]:
    logger.debug("list_clients called")
    with get_connection() as conn:
        rows = conn.execute("SELECT * FROM clients ORDER BY name").fetchall()
    logger.debug("list_clients returning %d records", len(rows))
    return [Client(**dict(r)) for r in rows]


def update_client(client_id: int, **fields) -> Client:
    """Partially update a client's mutable fields (name, industry, contact_email, country)."""
    logger.debug("update_client id=%s fields=%s", client_id, fields)
    allowed = {"name", "industry", "contact_email", "country"}
    updates = {k: v for k, v in fields.items() if k in allowed and v is not None}
    if not updates:
        raise ValidationError("No valid fields provided to update.")

    existing = get_client(client_id)  # raises NotFoundError if missing

    set_clause = ", ".join(f"{k} = ?" for k in updates)
    params = list(updates.values()) + [client_id]
    try:
        with get_connection() as conn:
            conn.execute(f"UPDATE clients SET {set_clause} WHERE id = ?", params)
    except sqlite3.IntegrityError as exc:
        logger.warning("Update violates uniqueness constraint: %s", exc)
        raise DuplicateRecordError(str(exc)) from exc

    logger.info("Client updated: id=%s fields=%s", client_id, list(updates.keys()))
    merged = {**existing.__dict__, **updates}
    return Client(**merged)


def delete_client(client_id: int) -> None:
    logger.debug("delete_client called id=%s", client_id)
    get_client(client_id)  # ensures it exists, raises NotFoundError otherwise
    with get_connection() as conn:
        conn.execute("DELETE FROM clients WHERE id = ?", (client_id,))
    logger.info("Client deleted: id=%s", client_id)
