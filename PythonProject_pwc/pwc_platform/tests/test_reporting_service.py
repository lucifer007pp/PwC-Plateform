from app.services import (
    billing_service,
    client_service,
    consultant_service,
    engagement_service,
    reporting_service,
)


def test_engagement_summary_report(temp_db):
    client = client_service.create_client("Acme Corp", "Manufacturing", "cfo@acme.com")
    consultant = consultant_service.create_consultant("Alice Chen", "Manager", "Audit", 100.0, "alice@firm.com")
    engagement = engagement_service.create_engagement(
        client.id, "FY2026 Audit", "Audit", "2026-01-01", 5000, end_date="2026-06-01"
    )
    billing_service.log_time(engagement.id, consultant.id, "2026-01-10", 10, True)

    rows = reporting_service.engagement_summary_report()
    assert len(rows) == 1
    row = rows[0]
    assert row["client_name"] == "Acme Corp"
    assert row["billable_spend"] == 1000.0
    assert row["remaining_budget"] == 4000.0


def test_firm_revenue_summary(temp_db):
    client = client_service.create_client("Acme Corp", "Manufacturing", "cfo@acme.com")
    consultant = consultant_service.create_consultant("Alice Chen", "Manager", "Audit", 100.0, "alice@firm.com")
    engagement = engagement_service.create_engagement(
        client.id, "FY2026 Audit", "Audit", "2026-01-01", 5000, end_date="2026-06-01"
    )
    billing_service.log_time(engagement.id, consultant.id, "2026-01-10", 10, True)
    invoice = billing_service.generate_invoice(engagement.id)
    billing_service.mark_invoice_paid(invoice.id)

    summary = reporting_service.firm_revenue_summary()
    assert summary["total_invoiced"] == 1000.0
    assert summary["total_paid"] == 1000.0
    assert summary["total_outstanding"] == 0.0
    assert summary["client_count"] == 1
    assert summary["engagement_count"] == 1


def test_export_report_to_csv(temp_db, tmp_path, monkeypatch):
    monkeypatch.setattr(reporting_service, "REPORTS_DIR", tmp_path)
    rows = [{"a": 1, "b": 2}, {"a": 3, "b": 4}]
    out_path = reporting_service.export_report_to_csv(rows, "test_report.csv")
    assert out_path.exists()
    content = out_path.read_text()
    assert "a,b" in content
    assert "1,2" in content
