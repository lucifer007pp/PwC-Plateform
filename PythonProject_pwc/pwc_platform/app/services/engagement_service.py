"""
engagement_service.py
----------------------
Business logic for Engagements: audits, tax filings, advisory/consulting
projects that a firm runs for a client.
"""

from __future__ import annotations

import sqlite3
from datetime import date, datetime
from typing import List, Optional

from app.database import get_connection
from app.exceptions import BusinessRuleError, NotFoundError, ValidationError
from app.logger_config import get_logger
from app.models.entities import Engagement, EngagementStatus, EngagementType
from app.services import client_service, consultant_service

logger = get_logger(__name__)


def _validate_date(value: str, field_name: str) -> None:
    try:
        datetime.strptime(value, "%Y-%m-%d")
    except (ValueError, TypeError) as exc:
        raise ValidationError(f"{field_name} must be YYYY-MM-DD, got {value!r}") from exc


def create_engagement(
    client_id: int,
    title: str,
    engagement_type: str,
    start_date: str,
    budget: float,
    end_date: Optional[str] = None,
    lead_consultant_id: Optional[int] = None,
    status: str = EngagementStatus.PLANNED.value,
) -> Engagement:
    logger.debug(
        "create_engagement called: client_id=%s title=%s type=%s budget=%s",
        client_id, title, engagement_type, budget,
    )

    if not title or not title.strip():
        raise ValidationError("Engagement title cannot be empty.")
    if engagement_type not in {e.value for e in EngagementType}:
        raise ValidationError(f"Invalid engagement_type: {engagement_type!r}")
    if status not in {s.value for s in EngagementStatus}:
        raise ValidationError(f"Invalid status: {status!r}")
    if budget is None or budget < 0:
        raise ValidationError("budget must be a non-negative number.")
    _validate_date(start_date, "start_date")
    if end_date:
        _validate_date(end_date, "end_date")
        if end_date < start_date:
            raise ValidationError("end_date cannot be before start_date.")

    # Referential checks -- fail fast with clear errors rather than a raw FK violation.
    client_service.get_client(client_id)  # raises NotFoundError if missing
    if lead_consultant_id is not None:
        consultant_service.get_consultant(lead_consultant_id)

    with get_connection() as conn:
        cur = conn.execute(
            "INSERT INTO engagements "
            "(client_id, title, engagement_type, status, start_date, end_date, budget, lead_consultant_id) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (client_id, title.strip(), engagement_type, status, start_date, end_date, budget, lead_consultant_id),
        )
        new_id = cur.lastrowid

    logger.info("Engagement created: id=%s title=%s client_id=%s", new_id, title, client_id)
    return Engagement(
        id=new_id, client_id=client_id, title=title, engagement_type=EngagementType(engagement_type),
        status=EngagementStatus(status), start_date=start_date, end_date=end_date,
        budget=budget, lead_consultant_id=lead_consultant_id,
    )


def get_engagement(engagement_id: int) -> Engagement:
    logger.debug("get_engagement id=%s", engagement_id)
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM engagements WHERE id = ?", (engagement_id,)).fetchone()
    if row is None:
        logger.warning("Engagement not found: id=%s", engagement_id)
        raise NotFoundError(f"No engagement with id={engagement_id}")
    d = dict(row)
    d["engagement_type"] = EngagementType(d["engagement_type"])
    d["status"] = EngagementStatus(d["status"])
    return Engagement(**d)


def list_engagements(client_id: Optional[int] = None, status: Optional[str] = None) -> List[Engagement]:
    logger.debug("list_engagements client_id=%s status=%s", client_id, status)
    query = "SELECT * FROM engagements WHERE 1=1"
    params: list = []
    if client_id is not None:
        query += " AND client_id = ?"
        params.append(client_id)
    if status is not None:
        query += " AND status = ?"
        params.append(status)
    query += " ORDER BY start_date DESC"

    with get_connection() as conn:
        rows = conn.execute(query, params).fetchall()

    results = []
    for r in rows:
        d = dict(r)
        d["engagement_type"] = EngagementType(d["engagement_type"])
        d["status"] = EngagementStatus(d["status"])
        results.append(Engagement(**d))
    logger.debug("list_engagements returning %d records", len(results))
    return results


def update_status(engagement_id: int, new_status: str) -> Engagement:
    """Transition an engagement's status, enforcing simple business rules."""
    logger.debug("update_status engagement_id=%s new_status=%s", engagement_id, new_status)
    if new_status not in {s.value for s in EngagementStatus}:
        raise ValidationError(f"Invalid status: {new_status!r}")

    engagement = get_engagement(engagement_id)

    if engagement.status == EngagementStatus.CLOSED:
        logger.warning(
            "Attempted to change status of a CLOSED engagement id=%s", engagement_id
        )
        raise BusinessRuleError("Cannot change the status of a CLOSED engagement.")

    with get_connection() as conn:
        conn.execute("UPDATE engagements SET status = ? WHERE id = ?", (new_status, engagement_id))

    logger.info("Engagement %s status changed: %s -> %s", engagement_id, engagement.status.value, new_status)
    engagement.status = EngagementStatus(new_status)
    return engagement
