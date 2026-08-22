"""
reporting_service.py
----------------------
Aggregate, firm-wide reporting: engagement summaries, revenue, and
risk dashboards. Also supports exporting a report to CSV, mirroring the
kind of exportable deliverables a firm produces for internal management.
"""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any, Dict, List

from app.database import get_connection
from app.logger_config import get_logger

logger = get_logger(__name__)

BASE_DIR = Path(__file__).resolve().parent.parent.parent
REPORTS_DIR = BASE_DIR / "reports"
REPORTS_DIR.mkdir(parents=True, exist_ok=True)


def engagement_summary_report() -> List[Dict[str, Any]]:
    """
    One row per engagement with: client name, status, budget, billable spend,
    remaining budget, and latest risk score/level (if assessed).
    """
    logger.debug("Building engagement_summary_report")
    query = """
    SELECT
        e.id AS engagement_id,
        c.name AS client_name,
        e.title AS title,
        e.engagement_type AS engagement_type,
        e.status AS status,
        e.budget AS budget,
        COALESCE(SUM(CASE WHEN te.billable = 1 THEN te.hours * cons.hourly_rate ELSE 0 END), 0) AS billable_spend,
        COALESCE(SUM(te.hours), 0) AS total_hours
    FROM engagements e
    JOIN clients c ON c.id = e.client_id
    LEFT JOIN time_entries te ON te.engagement_id = e.id
    LEFT JOIN consultants cons ON cons.id = te.consultant_id
    GROUP BY e.id
    ORDER BY e.start_date DESC
    """
    with get_connection() as conn:
        rows = [dict(r) for r in conn.execute(query).fetchall()]

    for row in rows:
        row["billable_spend"] = round(row["billable_spend"], 2)
        row["remaining_budget"] = round(row["budget"] - row["billable_spend"], 2)

        latest_risk = conn_latest_risk(row["engagement_id"])
        row["latest_risk_score"] = latest_risk["risk_score"] if latest_risk else None
        row["latest_risk_level"] = latest_risk["risk_level"] if latest_risk else "Not Assessed"

    logger.info("engagement_summary_report built with %d rows", len(rows))
    return rows


def conn_latest_risk(engagement_id: int):
    """Helper: fetch the most recent risk assessment row for an engagement."""
    with get_connection() as conn:
        row = conn.execute(
            "SELECT risk_score, risk_level FROM risk_assessments "
            "WHERE engagement_id = ? ORDER BY assessed_on DESC LIMIT 1",
            (engagement_id,),
        ).fetchone()
    return dict(row) if row else None


def firm_revenue_summary() -> Dict[str, Any]:
    """High-level firm totals: total invoiced, total paid, total outstanding."""
    logger.debug("Building firm_revenue_summary")
    with get_connection() as conn:
        total_invoiced = conn.execute("SELECT COALESCE(SUM(amount), 0) AS t FROM invoices").fetchone()["t"]
        total_paid = conn.execute(
            "SELECT COALESCE(SUM(amount), 0) AS t FROM invoices WHERE status = 'Paid'"
        ).fetchone()["t"]
        engagement_count = conn.execute("SELECT COUNT(*) AS c FROM engagements").fetchone()["c"]
        client_count = conn.execute("SELECT COUNT(*) AS c FROM clients").fetchone()["c"]

    summary = {
        "total_invoiced": round(total_invoiced, 2),
        "total_paid": round(total_paid, 2),
        "total_outstanding": round(total_invoiced - total_paid, 2),
        "engagement_count": engagement_count,
        "client_count": client_count,
    }
    logger.info("firm_revenue_summary: %s", summary)
    return summary


def export_report_to_csv(rows: List[Dict[str, Any]], filename: str) -> Path:
    """Write a list-of-dicts report to reports/<filename>.csv and return the path."""
    logger.debug("Exporting report to CSV: filename=%s rows=%d", filename, len(rows))
    if not rows:
        logger.warning("export_report_to_csv called with no rows; writing header-only file")

    out_path = REPORTS_DIR / filename
    fieldnames = list(rows[0].keys()) if rows else []
    try:
        with open(out_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)
        logger.info("Report exported to %s (%d rows)", out_path, len(rows))
    except OSError:
        logger.exception("Failed writing CSV report to %s", out_path)
        raise
    return out_path
