import pytest

from app.exceptions import DuplicateRecordError, NotFoundError, ValidationError
from app.services import client_service


def test_create_and_get_client(temp_db):
    c = client_service.create_client("Acme Corp", "Manufacturing", "cfo@acme.com", "USA")
    assert c.id is not None
    fetched = client_service.get_client(c.id)
    assert fetched.name == "Acme Corp"
    assert fetched.industry == "Manufacturing"


def test_create_client_invalid_email(temp_db):
    with pytest.raises(ValidationError):
        client_service.create_client("Acme Corp", "Manufacturing", "not-an-email")


def test_create_client_empty_name(temp_db):
    with pytest.raises(ValidationError):
        client_service.create_client("   ", "Manufacturing", "cfo@acme.com")


def test_duplicate_client_name_rejected(temp_db):
    client_service.create_client("Acme Corp", "Manufacturing", "cfo@acme.com")
    with pytest.raises(DuplicateRecordError):
        client_service.create_client("Acme Corp", "Retail", "other@acme.com")


def test_get_missing_client_raises(temp_db):
    with pytest.raises(NotFoundError):
        client_service.get_client(9999)


def test_list_clients_sorted_by_name(temp_db):
    client_service.create_client("Zeta Inc", "Tech", "a@zeta.com")
    client_service.create_client("Alpha Inc", "Tech", "a@alpha.com")
    clients = client_service.list_clients()
    names = [c.name for c in clients]
    assert names == sorted(names)


def test_update_client(temp_db):
    c = client_service.create_client("Acme Corp", "Manufacturing", "cfo@acme.com")
    updated = client_service.update_client(c.id, industry="Retail")
    assert updated.industry == "Retail"


def test_delete_client(temp_db):
    c = client_service.create_client("Acme Corp", "Manufacturing", "cfo@acme.com")
    client_service.delete_client(c.id)
    with pytest.raises(NotFoundError):
        client_service.get_client(c.id)
