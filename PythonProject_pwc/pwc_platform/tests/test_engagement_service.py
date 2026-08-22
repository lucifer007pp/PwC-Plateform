import pytest

from app.exceptions import BusinessRuleError, NotFoundError, ValidationError
from app.models.entities import EngagementStatus
from app.services import client_service, engagement_service


@pytest.fixture()
def client_id(temp_db):
    c = client_service.create_client("Acme Corp", "Manufacturing", "cfo@acme.com")
    return c.id


def test_create_engagement(temp_db, client_id):
    e = engagement_service.create_engagement(
        client_id, "FY2026 Audit", "Audit", "2026-01-01", 50000, end_date="2026-06-01"
    )
    assert e.id is not None
    assert e.status == EngagementStatus.PLANNED


def test_create_engagement_invalid_type(temp_db, client_id):
    with pytest.raises(ValidationError):
        engagement_service.create_engagement(client_id, "Bad", "NotAType", "2026-01-01", 1000)


def test_create_engagement_end_before_start(temp_db, client_id):
    with pytest.raises(ValidationError):
        engagement_service.create_engagement(
            client_id, "Bad Dates", "Audit", "2026-06-01", 1000, end_date="2026-01-01"
        )


def test_create_engagement_missing_client(temp_db):
    with pytest.raises(NotFoundError):
        engagement_service.create_engagement(9999, "Ghost Client Job", "Audit", "2026-01-01", 1000)


def test_status_transition(temp_db, client_id):
    e = engagement_service.create_engagement(client_id, "Audit", "Audit", "2026-01-01", 1000)
    updated = engagement_service.update_status(e.id, "In Progress")
    assert updated.status == EngagementStatus.IN_PROGRESS


def test_cannot_change_status_of_closed_engagement(temp_db, client_id):
    e = engagement_service.create_engagement(client_id, "Audit", "Audit", "2026-01-01", 1000)
    engagement_service.update_status(e.id, "Closed")
    with pytest.raises(BusinessRuleError):
        engagement_service.update_status(e.id, "In Progress")
