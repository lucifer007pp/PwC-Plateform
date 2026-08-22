"""
entities.py
-----------
Core domain models for the platform, expressed as dataclasses.

Domain overview (mirrors a Big-4-style professional services firm):
  * Client        -- an organization the firm serves
  * Consultant     -- a firm employee who works on engagements
  * Engagement     -- a project/audit/advisory contract for a client
  * TimeEntry      -- hours logged by a consultant against an engagement
  * Invoice        -- a bill generated from an engagement's billable hours
  * RiskAssessment -- an audit-risk scoring record for an engagement
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Optional


class EngagementType(str, Enum):
    AUDIT = "Audit"
    TAX = "Tax"
    ADVISORY = "Advisory"
    CONSULTING = "Consulting"
    RISK_ASSURANCE = "Risk Assurance"


class EngagementStatus(str, Enum):
    PLANNED = "Planned"
    IN_PROGRESS = "In Progress"
    ON_HOLD = "On Hold"
    COMPLETED = "Completed"
    CLOSED = "Closed"


class RiskLevel(str, Enum):
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"
    CRITICAL = "Critical"


class InvoiceStatus(str, Enum):
    DRAFT = "Draft"
    SENT = "Sent"
    PAID = "Paid"
    OVERDUE = "Overdue"


@dataclass
class Client:
    id: Optional[int]
    name: str
    industry: str
    contact_email: str
    country: str = "N/A"
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


@dataclass
class Consultant:
    id: Optional[int]
    name: str
    role: str          # e.g. Partner, Manager, Senior Associate, Associate
    department: str    # e.g. Audit, Tax, Advisory
    hourly_rate: float
    email: str


@dataclass
class Engagement:
    id: Optional[int]
    client_id: int
    title: str
    engagement_type: EngagementType
    status: EngagementStatus
    start_date: str
    end_date: Optional[str]
    budget: float
    lead_consultant_id: Optional[int] = None


@dataclass
class TimeEntry:
    id: Optional[int]
    engagement_id: int
    consultant_id: int
    work_date: str
    hours: float
    billable: bool
    description: str = ""


@dataclass
class Invoice:
    id: Optional[int]
    engagement_id: int
    issue_date: str
    amount: float
    status: InvoiceStatus
    due_date: Optional[str] = None


@dataclass
class RiskAssessment:
    id: Optional[int]
    engagement_id: int
    assessed_on: str
    risk_score: float          # 0-100 composite score
    risk_level: RiskLevel
    notes: str = ""
