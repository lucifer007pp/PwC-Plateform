"""
cli.py
------
Command-line interface for the PwC-style professional services platform.

Run with:
    python -m app.cli
    python -m app.cli --debug        # force verbose console debug logging
    python -m app.cli --demo         # reset DB and load demo/sample data
"""

from __future__ import annotations

import argparse
import sys

from app.database import init_db, reset_db
from app.exceptions import PwcPlatformError
from app.logger_config import get_logger, set_debug_mode
from app.services import (
    billing_service,
    client_service,
    consultant_service,
    engagement_service,
    reporting_service,
    risk_analytics,
)

logger = get_logger(__name__)

MENU = """
================= PwC-Style Platform =================
 1. List clients
 2. Add client
 3. List consultants
 4. Add consultant
 5. List engagements
 6. Add engagement
 7. Log time entry
 8. Generate invoice
 9. Run risk assessment
10. Engagement summary report (+ CSV export)
11. Firm revenue summary
 0. Exit
========================================================
"""


def _prompt(label: str) -> str:
    return input(f"{label}: ").strip()


def action_list_clients() -> None:
    clients = client_service.list_clients()
    if not clients:
        print("No clients yet.")
        return
    for c in clients:
        print(f"[{c.id}] {c.name} | {c.industry} | {c.contact_email} | {c.country}")


def action_add_client() -> None:
    name = _prompt("Client name")
    industry = _prompt("Industry")
    email = _prompt("Contact email")
    country = _prompt("Country (blank = N/A)") or "N/A"
    client = client_service.create_client(name, industry, email, country)
    print(f"Created client #{client.id}: {client.name}")


def action_list_consultants() -> None:
    consultants = consultant_service.list_consultants()
    if not consultants:
        print("No consultants yet.")
        return
    for c in consultants:
        print(f"[{c.id}] {c.name} | {c.role} | {c.department} | ${c.hourly_rate}/hr")


def action_add_consultant() -> None:
    name = _prompt("Consultant name")
    role = _prompt("Role (Partner/Director/Senior Manager/Manager/Senior Associate/Associate)")
    dept = _prompt("Department (Audit/Tax/Advisory/...)")
    rate = float(_prompt("Hourly rate"))
    email = _prompt("Email")
    c = consultant_service.create_consultant(name, role, dept, rate, email)
    print(f"Created consultant #{c.id}: {c.name}")


def action_list_engagements() -> None:
    engagements = engagement_service.list_engagements()
    if not engagements:
        print("No engagements yet.")
        return
    for e in engagements:
        print(f"[{e.id}] {e.title} | {e.engagement_type.value} | {e.status.value} | "
              f"budget=${e.budget} | client_id={e.client_id}")


def action_add_engagement() -> None:
    client_id = int(_prompt("Client ID"))
    title = _prompt("Engagement title")
    etype = _prompt("Type (Audit/Tax/Advisory/Consulting/Risk Assurance)")
    start = _prompt("Start date (YYYY-MM-DD)")
    end = _prompt("End date (YYYY-MM-DD, blank = none)") or None
    budget = float(_prompt("Budget"))
    lead_raw = _prompt("Lead consultant ID (blank = none)")
    lead_id = int(lead_raw) if lead_raw else None
    e = engagement_service.create_engagement(client_id, title, etype, start, budget, end, lead_id)
    print(f"Created engagement #{e.id}: {e.title}")


def action_log_time() -> None:
    engagement_id = int(_prompt("Engagement ID"))
    consultant_id = int(_prompt("Consultant ID"))
    work_date = _prompt("Work date (YYYY-MM-DD)")
    hours = float(_prompt("Hours"))
    billable_raw = _prompt("Billable? (y/n)").lower()
    billable = billable_raw != "n"
    description = _prompt("Description (optional)")
    te = billing_service.log_time(engagement_id, consultant_id, work_date, hours, billable, description)
    print(f"Logged time entry #{te.id}: {te.hours}h on engagement {te.engagement_id}")


def action_generate_invoice() -> None:
    engagement_id = int(_prompt("Engagement ID"))
    inv = billing_service.generate_invoice(engagement_id)
    print(f"Invoice #{inv.id} generated: ${inv.amount} due {inv.due_date}")


def action_run_risk_assessment() -> None:
    engagement_id = int(_prompt("Engagement ID"))
    notes = _prompt("Notes (optional)")
    ra = risk_analytics.assess_engagement_risk(engagement_id, notes)
    print(f"Risk assessment #{ra.id}: score={ra.risk_score} level={ra.risk_level.value}")


def action_engagement_summary_report() -> None:
    rows = reporting_service.engagement_summary_report()
    if not rows:
        print("No engagements to report on.")
        return
    for r in rows:
        print(
            f"#{r['engagement_id']} {r['title']} ({r['client_name']}) | status={r['status']} | "
            f"budget=${r['budget']} spend=${r['billable_spend']} remaining=${r['remaining_budget']} | "
            f"risk={r['latest_risk_level']}"
        )
    path = reporting_service.export_report_to_csv(rows, "engagement_summary.csv")
    print(f"Exported CSV to {path}")


def action_firm_revenue_summary() -> None:
    summary = reporting_service.firm_revenue_summary()
    for k, v in summary.items():
        print(f"{k}: {v}")


ACTIONS = {
    "1": action_list_clients,
    "2": action_add_client,
    "3": action_list_consultants,
    "4": action_add_consultant,
    "5": action_list_engagements,
    "6": action_add_engagement,
    "7": action_log_time,
    "8": action_generate_invoice,
    "9": action_run_risk_assessment,
    "10": action_engagement_summary_report,
    "11": action_firm_revenue_summary,
}


def run_menu_loop() -> None:
    while True:
        print(MENU)
        choice = input("Choose an option: ").strip()
        if choice == "0":
            print("Goodbye.")
            break
        action = ACTIONS.get(choice)
        if not action:
            print("Invalid choice, try again.")
            continue
        try:
            action()
        except PwcPlatformError as exc:
            logger.warning("Handled application error in CLI: %s", exc)
            print(f"Error: {exc}")
        except ValueError as exc:
            logger.warning("Invalid user input in CLI: %s", exc)
            print(f"Invalid input: {exc}")
        except Exception:
            logger.exception("Unexpected error handling menu choice %s", choice)
            print("An unexpected error occurred. Check logs/debug.log for details.")


def load_demo_data() -> None:
    """Seed the database with representative sample data for demo/testing."""
    logger.info("Loading demo data...")
    reset_db()

    acme = client_service.create_client("Acme Manufacturing", "Manufacturing", "cfo@acme.com", "USA")
    globex = client_service.create_client("Globex Retail", "Retail", "finance@globex.com", "UK")

    alice = consultant_service.create_consultant("Alice Chen", "Manager", "Audit", 150.0, "alice.chen@firm.com")
    bob = consultant_service.create_consultant("Bob Smith", "Senior Associate", "Advisory", 110.0, "bob.smith@firm.com")

    eng1 = engagement_service.create_engagement(
        acme.id, "FY2026 Statutory Audit", "Audit", "2026-01-05", 50000,
        end_date="2026-04-30", lead_consultant_id=alice.id, status="In Progress",
    )
    eng2 = engagement_service.create_engagement(
        globex.id, "Digital Transformation Advisory", "Advisory", "2026-02-01", 80000,
        end_date="2026-08-01", lead_consultant_id=bob.id, status="In Progress",
    )

    billing_service.log_time(eng1.id, alice.id, "2026-01-10", 8, True, "Planning meeting")
    billing_service.log_time(eng1.id, alice.id, "2026-01-15", 6, True, "Fieldwork")
    billing_service.log_time(eng2.id, bob.id, "2026-02-05", 7, True, "Requirements gathering")

    billing_service.generate_invoice(eng1.id)
    risk_analytics.assess_engagement_risk(eng1.id, "Initial planning-stage assessment")
    risk_analytics.assess_engagement_risk(eng2.id, "Initial planning-stage assessment")

    logger.info("Demo data loaded successfully.")
    print("Demo data loaded: 2 clients, 2 consultants, 2 engagements, time entries, an invoice, and risk scores.")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="PwC-style Professional Services Platform CLI")
    parser.add_argument("--debug", action="store_true", help="Force verbose DEBUG console logging")
    parser.add_argument("--demo", action="store_true", help="Reset DB and load demo/sample data, then exit")
    args = parser.parse_args(argv)

    if args.debug:
        set_debug_mode(True)

    logger.debug("Starting application. args=%s", args)
    init_db()

    if args.demo:
        load_demo_data()
        return 0

    try:
        run_menu_loop()
    except KeyboardInterrupt:
        print("\nInterrupted. Goodbye.")
        logger.info("Application interrupted by user (KeyboardInterrupt)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
