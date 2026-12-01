# Testing MediTrack

## Setup

Use Python 3.11 or later. From the folder containing `app.py`:

```bash
python -m venv .venv
# Windows PowerShell:  .venv\Scripts\Activate.ps1
# macOS / Linux:       source .venv/bin/activate
python -m pip install -r requirements-dev.txt
```

Chrome is needed for the Selenium suite. Selenium Manager resolves a matching
driver. Set `CHROME_BINARY` if Chrome is outside its standard location.

## Run

```bash
pytest                              # all tests (unit + Selenium UI tests)
pytest -m unit                      # helper and model tests
pytest -m unit --cov=app --cov=models --cov=database --cov-report=term-missing
pytest -m ui -v                     # headless Chrome
pytest -m ui --headed -v            # visible Chrome for debugging
```

`--headed` is registered in the root `tests/conftest.py`. Explicit Selenium waits
default to 8 seconds; set `MEDITRACK_UI_WAIT_SECONDS` to change the timeout.

## Isolation

- `tests/conftest.py` sets `MEDITRACK_DATABASE_URI` to a temporary SQLite file
  before importing the Flask app and verifies the resolved path exactly matches
  that temporary file, never `instance/medicine_tracker.db`.
- A fresh schema is created and dropped for every test. The temporary directory
  is removed after the session.
- Every UI test starts a dedicated Flask process and `ui_test.sqlite3` under
  pytest's temporary directory. The UI server refuses to start without its
  explicit test-mode flag and dedicated database name.
- Browser failure diagnostics are best-effort; Chrome is always shut down.

## Layout

```text
tests/
  conftest.py                    shared fixtures, DB guard, --headed option
  helpers.py                     isolated data seeding helpers
  unit/                          password, model, expiry, and helper tests
  ui/
    conftest.py                  isolated server, browser, and logged_in fixtures
    pages/                       Page Object Model package (auth, dashboard, medicines, reports)
    server.py                    UI-only server bootstrap and seed data
    test_user_workflows.py       core auth, inventory, sale, and modal browser workflows
    test_reports_and_alerts.py   dashboard alerts, transactions, and expired medicines workflows
docs/
  ISSUE_PLAN.md                  planned work items (GitHub issues)
  KNOWN_ISSUES.md                known starter-app defects and scope notes
```

## Application configuration

Normal app behavior keeps its original defaults. The test environment overrides
the database URI and secret before importing `app.py`. The app maps its checked-in
uppercase `Static/` directory to Flask's `/static` route for case-sensitive systems:

```python
app = Flask(__name__, static_folder='Static', static_url_path='/static')
app.config['SECRET_KEY'] = os.environ.get('MEDITRACK_SECRET_KEY', 'your-secret-key-here')
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('MEDITRACK_DATABASE_URI', 'sqlite:///medicine_tracker.db')
```

## CI

`.github/workflows/ci.yml` runs unit tests with coverage on pushes to `main`
and on pull requests, across Python 3.11 and 3.12. `.github/workflows/ui-tests.yml`
runs headless Chrome tests separately with the same branch/PR trigger split to
avoid duplicate runs on PR branches, with a job timeout and cancellation of
superseded runs.

## Selenium coverage

The browser suite checks successful and failed login, registration validation,
protected dashboard access, dashboard expiring/low-stock alerts, medicine
creation and expiry validation, inventory search and its empty state, editing
and deletion, insufficient stock, the stock modal, sales history, transactions
history, expired medicines reporting, and browser-applied local CSS, JS, and
vendored Bootstrap/Font Awesome assets (offline-safe).
