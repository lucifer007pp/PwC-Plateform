# PwC-Style Professional Services Platform

An end-to-end Python project simulating the core operations of a Big-4-style
consulting/audit firm ("PwC-like company"): client management, staffing,
engagement (project) tracking, timesheets & billing, audit-style risk
analytics, and firm-wide reporting. Built with a layered architecture,
full DEBUG-level logging throughout, input validation, and a pytest suite.

## Domain model

| Entity          | Description                                                   |
|-----------------|----------------------------------------------------------------|
| Client          | An organization the firm serves                               |
| Consultant      | A firm employee (Partner, Manager, Associate, ...)             |
| Engagement      | An audit / tax / advisory / consulting project for a client    |
| TimeEntry       | Hours a consultant logs against an engagement                  |
| Invoice         | A bill generated from an engagement's billable hours           |
| RiskAssessment  | A composite audit-risk score for an engagement                 |

## Project structure

```
pwc_platform/
├── app/
│   ├── cli.py                  # Interactive CLI entry point
│   ├── database.py             # SQLite connection + schema management
│   ├── exceptions.py           # Custom exception hierarchy
│   ├── logger_config.py        # Centralized DEBUG-level logging setup
│   ├── models/
│   │   └── entities.py         # Dataclasses & enums for the domain model
│   └── services/
│       ├── client_service.py       # Client CRUD + validation
│       ├── consultant_service.py   # Consultant CRUD + validation
│       ├── engagement_service.py   # Engagement lifecycle & status rules
│       ├── billing_service.py      # Timesheets, billable calc, invoicing
│       ├── risk_analytics.py       # Composite audit-risk scoring engine
│       └── reporting_service.py    # Firm-wide summaries + CSV export
├── tests/                      # pytest suite (one file per service)
├── data/                       # SQLite DB file lives here at runtime
├── logs/                       # Rotating debug.log lives here at runtime
├── reports/                    # CSV report exports land here
├── verify_smoke.py             # Dependency-free end-to-end smoke test
├── requirements.txt
└── README.md
```

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Running the app

```bash
# Load a full set of demo/sample data (2 clients, 2 consultants,
# 2 engagements, timesheets, an invoice, and risk scores), then exit:
python3 -m app.cli --demo

# Launch the interactive menu:
python3 -m app.cli

# Force verbose DEBUG logs on the console (file logging is always DEBUG):
python3 -m app.cli --debug
```

The SQLite database is created automatically at `data/pwc_platform.db` on
first run — no manual setup required.

## Debugging & logs

Every service function logs a `DEBUG` line on entry, key intermediate
values, and either an `INFO` line on success or a `WARNING`/`ERROR` on
failure. This is centralized in `app/logger_config.py`:

* **Console** shows `INFO+` by default, or `DEBUG+` with `--debug` /
  `PWC_DEBUG=true`.
* **`logs/debug.log`** always captures everything at `DEBUG` level
  (rotating, 5 x 2 MB backups), so you can always go back and see exactly
  what happened, even if the console was quiet.

Example:

```
2026-08-22 15:27:15 | DEBUG | pwc_platform.app.services.risk_analytics | assess_engagement_risk engagement_id=2
2026-08-22 15:27:15 | DEBUG | pwc_platform.app.services.risk_analytics | Budget risk for engagement_id=2: spend=770.00 budget=80000.00 -> score=0.64
2026-08-22 15:27:15 | INFO  | pwc_platform.app.services.risk_analytics | Risk assessment saved: id=2 engagement_id=2 score=60.26 level=High
```

## Business rules enforced

* Client emails must be valid; client and consultant-email uniqueness is
  enforced at the DB layer and surfaced as a clean `DuplicateRecordError`.
* Engagement dates must be valid `YYYY-MM-DD`, and `end_date` cannot
  precede `start_date`.
* Time entries must be > 0 and <= 24 hours, and cannot be logged against a
  `CLOSED` engagement.
* Invoices cannot be generated with zero billable hours.
* A `CLOSED` engagement's status can never change again.

## Risk analytics

`risk_analytics.assess_engagement_risk()` computes a transparent, explainable
0–100 composite score from three weighted factors:

1. **Budget risk (40%)** — billable spend vs. budget.
2. **Schedule risk (35%)** — elapsed time vs. planned engagement length.
3. **Staffing concentration risk (25%)** — how much work sits with a single
   consultant (key-person risk).

Scores map to `Low` (<30), `Medium` (<55), `High` (<80), `Critical` (>=80).

## Testing

Two ways to verify correctness:

```bash
# 1) Full pytest suite (requires `pip install -r requirements.txt`)
pytest -v

# 2) Dependency-free smoke test (stdlib unittest only, no install needed)
python3 verify_smoke.py -v
```

The pytest suite (`tests/`) uses an isolated temp-file SQLite DB per test
(see `tests/conftest.py`) and covers validation errors, duplicate
detection, not-found handling, business-rule enforcement, billing math,
risk scoring, and reporting — for every service module.

## Extending the project

* Swap `sqlite3` for PostgreSQL by replacing `app/database.py`'s
  connection logic — the service layer only depends on the `get_connection()`
  context manager contract (row-dict access, commit/rollback).
* Add a REST API by wrapping the service-layer functions with FastAPI/Flask
  routes — no business logic lives in `cli.py`, so it's a thin layer to swap.
* Add authentication/roles by extending `Consultant` with a `permissions`
  field and gating service calls in `cli.py` or a future API layer.
