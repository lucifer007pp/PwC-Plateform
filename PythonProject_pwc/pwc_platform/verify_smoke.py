"""
verify_smoke.py
-----------------
Standalone, dependency-free smoke test (uses only the stdlib `unittest`)
that exercises the entire application end-to-end against a temp SQLite DB.

This exists purely to VERIFY correctness in environments without pytest
installed. The real test suite (pytest-based, with proper fixtures) lives
in tests/. Run this with:  python3 verify_smoke.py -v
"""

import sqlite3
import tempfile
import unittest
from contextlib import contextmanager
from pathlib import Path

from app import database as db_module
from app.services import (
    billing_service,
    client_service,
    consultant_service,
    engagement_service,
    reporting_service,
    risk_analytics,
)
from app.exceptions import (
    BusinessRuleError,
    DuplicateRecordError,
    NotFoundError,
    ValidationError,
)


def make_temp_connection_factory(db_path: Path):
    @contextmanager
    def _get_connection(db_path_arg=db_path):
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        try:
            yield conn
            conn.commit()
        except sqlite3.Error:
            conn.rollback()
            raise
        finally:
            conn.close()
    return _get_connection


class SmokeTest(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmpdir.name) / "smoke.db"
        conn_factory = make_temp_connection_factory(self.db_path)

        for mod in (db_module, billing_service, client_service, consultant_service,
                    engagement_service, reporting_service, risk_analytics):
            mod.get_connection = conn_factory

        db_module.init_db(self.db_path)

    def tearDown(self):
        self.tmpdir.cleanup()

    def test_full_lifecycle(self):
        # --- Clients -------------------------------------------------------
        acme = client_service.create_client("Acme Corp", "Manufacturing", "cfo@acme.com", "USA")
        self.assertIsNotNone(acme.id)

        with self.assertRaises(ValidationError):
            client_service.create_client("", "Manufacturing", "cfo@acme.com")

        with self.assertRaises(DuplicateRecordError):
            client_service.create_client("Acme Corp", "Retail", "other@acme.com")

        with self.assertRaises(NotFoundError):
            client_service.get_client(99999)

        # --- Consultants -----------------------------------------------------
        alice = consultant_service.create_consultant("Alice Chen", "Manager", "Audit", 150.0, "alice@firm.com")
        self.assertEqual(alice.hourly_rate, 150.0)

        with self.assertRaises(ValidationError):
            consultant_service.create_consultant("Bad Rate", "Manager", "Audit", -5, "bad@firm.com")

        # --- Engagements -----------------------------------------------------
        engagement = engagement_service.create_engagement(
            acme.id, "FY2026 Audit", "Audit", "2026-01-01", 10000, end_date="2026-06-01",
            lead_consultant_id=alice.id,
        )
        self.assertEqual(engagement.status.value, "Planned")

        updated = engagement_service.update_status(engagement.id, "In Progress")
        self.assertEqual(updated.status.value, "In Progress")

        # --- Timesheets & billing --------------------------------------------
        billing_service.log_time(engagement.id, alice.id, "2026-01-10", 8, True, "Planning")
        billing_service.log_time(engagement.id, alice.id, "2026-01-11", 4, True, "Fieldwork")
        billing_service.log_time(engagement.id, alice.id, "2026-01-12", 2, False, "Internal admin")

        total = billing_service.calculate_billable_amount(engagement.id)
        self.assertEqual(total, 1800.0)  # (8+4)*150, non-billable excluded

        with self.assertRaises(ValidationError):
            billing_service.log_time(engagement.id, alice.id, "2026-01-10", -1, True)

        invoice = billing_service.generate_invoice(engagement.id)
        self.assertEqual(invoice.amount, 1800.0)
        self.assertEqual(invoice.status.value, "Draft")

        paid = billing_service.mark_invoice_paid(invoice.id)
        self.assertEqual(paid.status.value, "Paid")

        # --- Risk analytics ----------------------------------------------------
        assessment = risk_analytics.assess_engagement_risk(engagement.id, "Interim check")
        self.assertTrue(0 <= assessment.risk_score <= 100)
        self.assertIn(assessment.risk_level.value, ("Low", "Medium", "High", "Critical"))

        # --- Business rule enforcement -----------------------------------------
        engagement_service.update_status(engagement.id, "Closed")
        with self.assertRaises(BusinessRuleError):
            billing_service.log_time(engagement.id, alice.id, "2026-01-20", 3, True)
        with self.assertRaises(BusinessRuleError):
            engagement_service.update_status(engagement.id, "In Progress")

        # --- Reporting ----------------------------------------------------------
        rows = reporting_service.engagement_summary_report()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["client_name"], "Acme Corp")
        self.assertEqual(rows[0]["billable_spend"], 1800.0)

        revenue = reporting_service.firm_revenue_summary()
        self.assertEqual(revenue["total_invoiced"], 1800.0)
        self.assertEqual(revenue["total_paid"], 1800.0)
        self.assertEqual(revenue["total_outstanding"], 0.0)

        csv_path = reporting_service.export_report_to_csv(rows, "smoke_test_report.csv")
        self.assertTrue(csv_path.exists())

        print("\n[SMOKE TEST] Full lifecycle passed:")
        print(f"  Client: {acme.name}")
        print(f"  Consultant: {alice.name}")
        print(f"  Engagement: {engagement.title} -> final status CLOSED")
        print(f"  Billable total: ${total}")
        print(f"  Invoice: #{invoice.id} -> PAID")
        print(f"  Risk score: {assessment.risk_score} ({assessment.risk_level.value})")
        print(f"  CSV report written to: {csv_path}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
