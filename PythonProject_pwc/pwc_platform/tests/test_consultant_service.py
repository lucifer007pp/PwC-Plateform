import pytest

from app.exceptions import DuplicateRecordError, ValidationError
from app.services import consultant_service


def test_create_consultant(temp_db):
    c = consultant_service.create_consultant("Alice Chen", "Manager", "Audit", 150.0, "alice@firm.com")
    assert c.id is not None
    assert c.hourly_rate == 150.0


def test_invalid_role_rejected(temp_db):
    with pytest.raises(ValidationError):
        consultant_service.create_consultant("Alice Chen", "Wizard", "Audit", 150.0, "alice@firm.com")


def test_negative_rate_rejected(temp_db):
    with pytest.raises(ValidationError):
        consultant_service.create_consultant("Alice Chen", "Manager", "Audit", -10.0, "alice@firm.com")


def test_duplicate_email_rejected(temp_db):
    consultant_service.create_consultant("Alice Chen", "Manager", "Audit", 150.0, "alice@firm.com")
    with pytest.raises(DuplicateRecordError):
        consultant_service.create_consultant("Alice C2", "Manager", "Tax", 140.0, "alice@firm.com")


def test_list_consultants_filtered_by_department(temp_db):
    consultant_service.create_consultant("Alice Chen", "Manager", "Audit", 150.0, "alice@firm.com")
    consultant_service.create_consultant("Bob Smith", "Senior Associate", "Advisory", 110.0, "bob@firm.com")
    audit_only = consultant_service.list_consultants(department="Audit")
    assert len(audit_only) == 1
    assert audit_only[0].name == "Alice Chen"
