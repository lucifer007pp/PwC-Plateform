"""
risk_analytics.py
-------------------
A simplified audit-risk scoring engine, in the spirit of the risk-assurance
work a firm like PwC performs on client engagements.

The composite risk score (0-100) is a weighted blend of three factors:
  1. Budget overrun ratio   -- billable spend vs. budget (financial risk)
  2. Schedule risk          -- days elapsed vs. planned engagement length
  3. Staffing concentration -- how much of the work sits with a single
                                 consultant (key-person / bus-factor risk)

This is intentionally simple and transparent (not a black box) so that
every score can be explained line-by-line -- important for anything
audit-adjacent.
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Optional

from app.database import get_connection
from app.exceptions import ValidationError
from app.logger_config import get_logger
from app.models.entities import RiskAssessment, RiskLevel
from app.services import billing_service, engagement_service

logger = get_logger(__name__)

# Weights must sum to 1.0
WEIGHT_BUDGET = 0.4
WEIGHT_SCHEDULE = 0.35
WEIGHT_CONCENTRATION = 0.25


def _budget_risk(engagement) -> float:
    """0-100: how far billable spend has crept past budget."""
    spend = billing_service.calculate_billable_amount(engagement.id)
    if engagement.budget <= 0:
        score = 100.0
    else:
        ratio = spend / engagement.budget
        # 0% used -> 0 risk, 100% used -> 60 risk, 150%+ used -> 100 risk
        score = min(100.0, max(0.0, ratio * 66.7))
    logger.debug("Budget risk for engagement_id=%s: spend=%.2f budget=%.2f -> score=%.2f",
                 engagement.id, spend, engagement.budget, score)
    return score


def _schedule_risk(engagement) -> float:
    """0-100: how far along the planned timeline we are without being closed."""
    start = datetime.strptime(engagement.start_date, "%Y-%m-%d").date()
    if engagement.end_date:
        end = datetime.strptime(engagement.end_date, "%Y-%m-%d").date()
    else:
        # No end date defined -- treat as moderate ongoing schedule risk
        logger.debug("No end_date for engagement_id=%s; using default schedule risk", engagement.id)
        return 40.0

    total_days = max((end - start).days, 1)
    elapsed_days = (date.today() - start).days
    ratio = elapsed_days / total_days
    score = min(100.0, max(0.0, ratio * 100))
    logger.debug("Schedule risk for engagement_id=%s: elapsed=%d/%d days -> score=%.2f",
                 engagement.id, elapsed_days, total_days, score)
    return score


def _staffing_concentration_risk(engagement_id: int) -> float:
    """0-100: risk from too much work concentrated in one consultant."""
    entries = billing_service.list_time_entries(engagement_id)
    if not entries:
        logger.debug("No time entries for engagement_id=%s; concentration risk = 0", engagement_id)
        return 0.0

    hours_by_consultant: dict[int, float] = {}
    total_hours = 0.0
    for e in entries:
        hours_by_consultant[e.consultant_id] = hours_by_consultant.get(e.consultant_id, 0.0) + e.hours
        total_hours += e.hours

    max_share = max(hours_by_consultant.values()) / total_hours if total_hours else 0.0
    # A single consultant doing 100% of work -> risk 100; evenly spread -> lower risk
    score = min(100.0, max_share * 100)
    logger.debug("Staffing concentration risk for engagement_id=%s: max_share=%.2f -> score=%.2f",
                 engagement_id, max_share, score)
    return score


def _risk_level_from_score(score: float) -> RiskLevel:
    if score < 30:
        return RiskLevel.LOW
    if score < 55:
        return RiskLevel.MEDIUM
    if score < 80:
        return RiskLevel.HIGH
    return RiskLevel.CRITICAL


def assess_engagement_risk(engagement_id: int, notes: str = "") -> RiskAssessment:
    """Compute and persist a composite risk assessment for an engagement."""
    logger.debug("assess_engagement_risk engagement_id=%s", engagement_id)
    engagement = engagement_service.get_engagement(engagement_id)  # NotFoundError if missing

    budget_score = _budget_risk(engagement)
    schedule_score = _schedule_risk(engagement)
    concentration_score = _staffing_concentration_risk(engagement_id)

    composite = round(
        budget_score * WEIGHT_BUDGET
        + schedule_score * WEIGHT_SCHEDULE
        + concentration_score * WEIGHT_CONCENTRATION,
        2,
    )
    level = _risk_level_from_score(composite)

    logger.debug(
        "Composite risk for engagement_id=%s: budget=%.2f schedule=%.2f concentration=%.2f -> composite=%.2f (%s)",
        engagement_id, budget_score, schedule_score, concentration_score, composite, level.value,
    )

    assessed_on = date.today().isoformat()
    with get_connection() as conn:
        cur = conn.execute(
            "INSERT INTO risk_assessments (engagement_id, assessed_on, risk_score, risk_level, notes) "
            "VALUES (?, ?, ?, ?, ?)",
            (engagement_id, assessed_on, composite, level.value, notes),
        )
        new_id = cur.lastrowid

    logger.info("Risk assessment saved: id=%s engagement_id=%s score=%.2f level=%s",
                new_id, engagement_id, composite, level.value)

    return RiskAssessment(
        id=new_id, engagement_id=engagement_id, assessed_on=assessed_on,
        risk_score=composite, risk_level=level, notes=notes,
    )


def list_risk_assessments(engagement_id: Optional[int] = None):
    logger.debug("list_risk_assessments engagement_id=%s", engagement_id)
    with get_connection() as conn:
        if engagement_id is not None:
            rows = conn.execute(
                "SELECT * FROM risk_assessments WHERE engagement_id = ? ORDER BY assessed_on DESC",
                (engagement_id,),
            ).fetchall()
        else:
            rows = conn.execute("SELECT * FROM risk_assessments ORDER BY assessed_on DESC").fetchall()
    results = []
    for r in rows:
        d = dict(r)
        d["risk_level"] = RiskLevel(d["risk_level"])
        results.append(RiskAssessment(**d))
    logger.debug("list_risk_assessments returning %d records", len(results))
    return results
