import pytest

from app.models.entities import RiskLevel
from app.services import billing_service, client_service, consultant_service, engagement_service, risk_analytics


@pytest.fixture()
def setup_engagement(temp_db):
    client = client_service.create_client("Acme Corp", "Manufacturing", "cfo@acme.com")
    consultant = consultant_service.create_consultant("Alice Chen", "Manager", "Audit", 100.0, "alice@firm.com")
    engagement = engagement_service.create_engagement(
        client.id, "FY2026 Audit", "Audit", "2020-01-01", 1000, end_date="2020-02-01"
    )
    return client, consultant, engagement


def test_assess_risk_no_activity_low_ish(temp_db, setup_engagement):
    _, _, engagement = setup_engagement
    assessment = risk_analytics.assess_engagement_risk(engagement.id)
    assert 0 <= assessment.risk_score <= 100
    assert assessment.risk_level in list(RiskLevel)


def test_assess_risk_over_budget_is_high(temp_db, setup_engagement):
    _, consultant, engagement = setup_engagement
    # Log far more billable hours than the $1000 budget allows (100 hrs * $100/hr = $10,000)
    billing_service.log_time(engagement.id, consultant.id, "2020-01-05", 24, True)
    billing_service.log_time(engagement.id, consultant.id, "2020-01-06", 24, True)
    billing_service.log_time(engagement.id, consultant.id, "2020-01-07", 24, True)
    billing_service.log_time(engagement.id, consultant.id, "2020-01-08", 24, True)
    assessment = risk_analytics.assess_engagement_risk(engagement.id)
    # Well past budget and past the (long-elapsed, since dates are in 2020) schedule window
    assert assessment.risk_score > 50
    assert assessment.risk_level in (RiskLevel.HIGH, RiskLevel.CRITICAL)


def test_list_risk_assessments(temp_db, setup_engagement):
    _, _, engagement = setup_engagement
    risk_analytics.assess_engagement_risk(engagement.id, "First pass")
    risk_analytics.assess_engagement_risk(engagement.id, "Second pass")
    results = risk_analytics.list_risk_assessments(engagement.id)
    assert len(results) == 2
