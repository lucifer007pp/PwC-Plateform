import pytest

from app.exceptions import BusinessRuleError, ValidationError
from app.services import billing_service, client_service, consultant_service, engagement_service


@pytest.fixture()
def setup_engagement(temp_db):
    client = client_service.create_client("Acme Corp", "Manufacturing", "cfo@acme.com")
    consultant = consultant_service.create_consultant("Alice Chen", "Manager", "Audit", 100.0, "alice@firm.com")
    engagement = engagement_service.create_engagement(
        client.id, "FY2026 Audit", "Audit", "2026-01-01", 10000, end_date="2026-06-01"
    )
    return client, consultant, engagement


def test_log_time_and_calculate_billable(temp_db, setup_engagement):
    _, consultant, engagement = setup_engagement
    billing_service.log_time(engagement.id, consultant.id, "2026-01-10", 8, True)
    billing_service.log_time(engagement.id, consultant.id, "2026-01-11", 4, True)
    total = billing_service.calculate_billable_amount(engagement.id)
    assert total == 1200.0  # 12 hours * $100/hr


def test_non_billable_hours_excluded(temp_db, setup_engagement):
    _, consultant, engagement = setup_engagement
    billing_service.log_time(engagement.id, consultant.id, "2026-01-10", 8, True)
    billing_service.log_time(engagement.id, consultant.id, "2026-01-11", 5, False)
    total = billing_service.calculate_billable_amount(engagement.id)
    assert total == 800.0


def test_log_time_negative_hours_rejected(temp_db, setup_engagement):
    _, consultant, engagement = setup_engagement
    with pytest.raises(ValidationError):
        billing_service.log_time(engagement.id, consultant.id, "2026-01-10", -3, True)


def test_log_time_over_24_hours_rejected(temp_db, setup_engagement):
    _, consultant, engagement = setup_engagement
    with pytest.raises(ValidationError):
        billing_service.log_time(engagement.id, consultant.id, "2026-01-10", 30, True)


def test_generate_invoice(temp_db, setup_engagement):
    _, consultant, engagement = setup_engagement
    billing_service.log_time(engagement.id, consultant.id, "2026-01-10", 10, True)
    invoice = billing_service.generate_invoice(engagement.id)
    assert invoice.amount == 1000.0
    assert invoice.status.value == "Draft"


def test_generate_invoice_with_no_hours_rejected(temp_db, setup_engagement):
    _, _, engagement = setup_engagement
    with pytest.raises(BusinessRuleError):
        billing_service.generate_invoice(engagement.id)


def test_cannot_log_time_on_closed_engagement(temp_db, setup_engagement):
    _, consultant, engagement = setup_engagement
    engagement_service.update_status(engagement.id, "Closed")
    with pytest.raises(BusinessRuleError):
        billing_service.log_time(engagement.id, consultant.id, "2026-01-10", 5, True)


def test_mark_invoice_paid(temp_db, setup_engagement):
    _, consultant, engagement = setup_engagement
    billing_service.log_time(engagement.id, consultant.id, "2026-01-10", 10, True)
    invoice = billing_service.generate_invoice(engagement.id)
    paid = billing_service.mark_invoice_paid(invoice.id)
    assert paid.status.value == "Paid"
