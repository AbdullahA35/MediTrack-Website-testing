# MediTrack

A Flask medicine inventory application for tracking stock, expiry dates, and sales.

## Features

- User registration and login
- Medicine inventory with search and category filters
- Expiry and low-stock alerts
- Stock updates, sales, and transaction history

## Technology

- Python and Flask
- Flask-SQLAlchemy with SQLite
- HTML templates, CSS, JavaScript, and locally vendored Bootstrap & Font Awesome

## Setup

Requirements: Python 3.11 or later and `pip`.

```bash
git clone https://github.com/niks1503/MediTrack-Website.git
cd MediTrack-Website
python -m venv .venv
```

Activate the environment, then install the application dependencies:

```bash
# Windows PowerShell
.venv\Scripts\Activate.ps1
# macOS / Linux
source .venv/bin/activate

python -m pip install -r requirements.txt
```

## Run

```bash
python app.py
```

On startup, `app.py` creates the SQLite tables with `db.create_all()` and starts
the Flask development server. Open <http://127.0.0.1:5000/> in a browser. The
database is created under Flask's `instance/` directory when the application
runs normally.

The checked-in front-end assets live in `Static/` (capital S); Flask serves them
at `/static/`. See [TESTING.md](TESTING.md) for setup and commands for the unit
and Selenium UI suites. Work-item planning is in
[docs/ISSUE_PLAN.md](docs/ISSUE_PLAN.md), and known starter-app defects are listed
in [docs/KNOWN_ISSUES.md](docs/KNOWN_ISSUES.md).
