"""
billing_service.py
--------------------
Timesheet (TimeEntry) logging and invoice generation, mirroring how a
professional services firm bills clients based on billable hours.
"""

from __future__ import annotations

from datetime import date, datetime
from typing import List, Optional

from app.database import get_connection
from app.exceptions import BusinessRuleError, NotFoundError, ValidationError
from app.logger_config import get_logger
from app.models.entities import Invoice, InvoiceStatus, TimeEntry
from app.services import consultant_service, engagement_service

logger = get_logger(__name__)


def log_time(
    engagement_id: int,
    consultant_id: int,
    work_date: str,
    hours: float,
    billable: bool = True,
    description: str = "",
) -> TimeEntry:
    logger.debug(
        "log_time engagement_id=%s consultant_id=%s hours=%s billable=%s",
        engagement_id, consultant_id, hours, billable,
    )
    if hours is None or hours <= 0:
        raise ValidationError("hours must be a positive number.")
    if hours > 24:
        raise ValidationError("hours cannot exceed 24 for a single day entry.")
    try:
        datetime.strptime(work_date, "%Y-%m-%d")
    except ValueError as exc:
        raise ValidationError(f"work_date must be YYYY-MM-DD, got {work_date!r}") from exc

    engagement = engagement_service.get_engagement(engagement_id)  # raises NotFoundError
    consultant_service.get_consultant(consultant_id)  # raises NotFoundError

    if engagement.status.value == "Closed":
        logger.warning("Rejected time entry on CLOSED engagement id=%s", engagement_id)
        raise BusinessRuleError("Cannot log time against a CLOSED engagement.")

    with get_connection() as conn:
        cur = conn.execute(
            "INSERT INTO time_entries (engagement_id, consultant_id, work_date, hours, billable, description) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (engagement_id, consultant_id, work_date, hours, int(billable), description),
        )
        new_id = cur.lastrowid

    logger.info(
        "Time entry logged: id=%s engagement_id=%s consultant_id=%s hours=%s",
        new_id, engagement_id, consultant_id, hours,
    )
    return TimeEntry(
        id=new_id, engagement_id=engagement_id, consultant_id=consultant_id,
        work_date=work_date, hours=hours, billable=billable, description=description,
    )


def list_time_entries(engagement_id: Optional[int] = None) -> List[TimeEntry]:
    logger.debug("list_time_entries engagement_id=%s", engagement_id)
    with get_connection() as conn:
        if engagement_id is not None:
            rows = conn.execute(
                "SELECT * FROM time_entries WHERE engagement_id = ? ORDER BY work_date", (engagement_id,)
            ).fetchall()
        else:
            rows = conn.execute("SELECT * FROM time_entries ORDER BY work_date").fetchall()
    entries = [TimeEntry(**{**dict(r), "billable": bool(r["billable"])}) for r in rows]
    logger.debug("list_time_entries returning %d records", len(entries))
    return entries


def calculate_billable_amount(engagement_id: int) -> float:
    """Sum(hours * consultant hourly_rate) for all BILLABLE time entries on an engagement."""
    logger.debug("calculate_billable_amount engagement_id=%s", engagement_id)
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT te.hours AS hours, c.hourly_rate AS hourly_rate
            FROM time_entries te
            JOIN consultants c ON c.id = te.consultant_id
            WHERE te.engagement_id = ? AND te.billable = 1
            """,
            (engagement_id,),
        ).fetchall()

    total = sum(r["hours"] * r["hourly_rate"] for r in rows)
    logger.debug("calculate_billable_amount engagement_id=%s -> %.2f (from %d entries)",
                 engagement_id, total, len(rows))
    return round(total, 2)


def generate_invoice(engagement_id: int, issue_date: Optional[str] = None,
                      due_in_days: int = 30) -> Invoice:
    """Create an invoice for an engagement based on accumulated billable hours."""
    logger.debug("generate_invoice engagement_id=%s", engagement_id)
    engagement_service.get_engagement(engagement_id)  # existence check

    amount = calculate_billable_amount(engagement_id)
    if amount <= 0:
        logger.warning("No billable amount to invoice for engagement_id=%s", engagement_id)
        raise BusinessRuleError("No billable hours recorded; cannot generate a zero-amount invoice.")

    issue_date = issue_date or date.today().isoformat()
    try:
        issue_dt = datetime.strptime(issue_date, "%Y-%m-%d").date()
    except ValueError as exc:
        raise ValidationError(f"issue_date must be YYYY-MM-DD, got {issue_date!r}") from exc

    due_date = date.fromordinal(issue_dt.toordinal() + due_in_days).isoformat()

    with get_connection() as conn:
        cur = conn.execute(
            "INSERT INTO invoices (engagement_id, issue_date, amount, status, due_date) "
            "VALUES (?, ?, ?, ?, ?)",
            (engagement_id, issue_date, amount, InvoiceStatus.DRAFT.value, due_date),
        )
        new_id = cur.lastrowid

    logger.info("Invoice generated: id=%s engagement_id=%s amount=%.2f due=%s",
                new_id, engagement_id, amount, due_date)
    return Invoice(id=new_id, engagement_id=engagement_id, issue_date=issue_date,
                    amount=amount, status=InvoiceStatus.DRAFT, due_date=due_date)


def list_invoices(engagement_id: Optional[int] = None) -> List[Invoice]:
    logger.debug("list_invoices engagement_id=%s", engagement_id)
    with get_connection() as conn:
        if engagement_id is not None:
            rows = conn.execute(
                "SELECT * FROM invoices WHERE engagement_id = ? ORDER BY issue_date", (engagement_id,)
            ).fetchall()
        else:
            rows = conn.execute("SELECT * FROM invoices ORDER BY issue_date").fetchall()
    invoices = []
    for r in rows:
        d = dict(r)
        d["status"] = InvoiceStatus(d["status"])
        invoices.append(Invoice(**d))
    logger.debug("list_invoices returning %d records", len(invoices))
    return invoices


def mark_invoice_paid(invoice_id: int) -> Invoice:
    logger.debug("mark_invoice_paid invoice_id=%s", invoice_id)
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM invoices WHERE id = ?", (invoice_id,)).fetchone()
        if row is None:
            logger.warning("Invoice not found: id=%s", invoice_id)
            raise NotFoundError(f"No invoice with id={invoice_id}")
        conn.execute("UPDATE invoices SET status = ? WHERE id = ?", (InvoiceStatus.PAID.value, invoice_id))

    d = dict(row)
    d["status"] = InvoiceStatus.PAID
    logger.info("Invoice marked PAID: id=%s", invoice_id)
    return Invoice(**d)
