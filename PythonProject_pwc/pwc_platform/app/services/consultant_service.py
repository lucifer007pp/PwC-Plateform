"""
consultant_service.py
----------------------
Business logic for managing Consultants (firm staff who deliver engagements).
"""

from __future__ import annotations

import re
import sqlite3
from typing import List

from app.database import get_connection
from app.exceptions import DuplicateRecordError, NotFoundError, ValidationError
from app.logger_config import get_logger
from app.models.entities import Consultant

logger = get_logger(__name__)

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

VALID_ROLES = {"Partner", "Director", "Senior Manager", "Manager", "Senior Associate", "Associate"}


def _validate_consultant(name: str, role: str, department: str, hourly_rate: float, email: str) -> None:
    logger.debug(
        "Validating consultant: name=%r role=%r dept=%r rate=%r email=%r",
        name, role, department, hourly_rate, email,
    )
    if not name or not name.strip():
        raise ValidationError("Consultant name cannot be empty.")
    if role not in VALID_ROLES:
        raise ValidationError(f"Invalid role {role!r}. Must be one of {sorted(VALID_ROLES)}")
    if not department or not department.strip():
        raise ValidationError("Department cannot be empty.")
    if hourly_rate is None or hourly_rate < 0:
        raise ValidationError("hourly_rate must be a non-negative number.")
    if not EMAIL_RE.match(email or ""):
        raise ValidationError(f"Invalid email: {email!r}")


def create_consultant(name: str, role: str, department: str, hourly_rate: float, email: str) -> Consultant:
    logger.debug("create_consultant called with name=%s role=%s", name, role)
    _validate_consultant(name, role, department, hourly_rate, email)
    try:
        with get_connection() as conn:
            cur = conn.execute(
                "INSERT INTO consultants (name, role, department, hourly_rate, email) "
                "VALUES (?, ?, ?, ?, ?)",
                (name.strip(), role, department.strip(), hourly_rate, email.strip()),
            )
            new_id = cur.lastrowid
        logger.info("Consultant created: id=%s name=%s role=%s", new_id, name, role)
        return Consultant(id=new_id, name=name, role=role, department=department,
                           hourly_rate=hourly_rate, email=email)
    except sqlite3.IntegrityError as exc:
        logger.warning("Duplicate consultant rejected: email=%s (%s)", email, exc)
        raise DuplicateRecordError(f"A consultant with email '{email}' already exists.") from exc


def get_consultant(consultant_id: int) -> Consultant:
    logger.debug("get_consultant id=%s", consultant_id)
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM consultants WHERE id = ?", (consultant_id,)).fetchone()
    if row is None:
        logger.warning("Consultant not found: id=%s", consultant_id)
        raise NotFoundError(f"No consultant with id={consultant_id}")
    return Consultant(**dict(row))


def list_consultants(department: str | None = None) -> List[Consultant]:
    logger.debug("list_consultants department=%s", department)
    with get_connection() as conn:
        if department:
            rows = conn.execute(
                "SELECT * FROM consultants WHERE department = ? ORDER BY name", (department,)
            ).fetchall()
        else:
            rows = conn.execute("SELECT * FROM consultants ORDER BY name").fetchall()
    logger.debug("list_consultants returning %d records", len(rows))
    return [Consultant(**dict(r)) for r in rows]
