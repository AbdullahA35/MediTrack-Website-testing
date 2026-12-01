# Issue Plan

This document lists the planned work items (to be created as GitHub issues). Owners and reviewers are
listed per item below.

| ID | Proposed issue title | Labels | Owner / reviewer | Depends on | Acceptance criteria |
|---|---|---|---|---|---|
| MT-01 | Correct setup and repository documentation | documentation, portability | Ahmed / Abdullah Amir | — | README uses the upstream repository URL, lists actual dependencies and startup behavior, and documents `Static/`; `Project Structure.txt` matches checked-in files. |
| MT-02 | Isolate pytest and Selenium databases | tests, safety | Abdullah Amir / Ahmed | MT-01 | Unit tests resolve only to pytest's temporary database; each UI run requires the dedicated test-mode flag and temporary SQLite path; production DB remains untouched. |
| MT-03 | Add modular unit test coverage | tests, backend | Ahmed / Abdullah Amir | MT-02 | Password, model, expiry, and helper unit coverage runs with exact reported outcomes. |
| MT-04 | Add Selenium Page Objects and workflow coverage | tests, selenium, frontend | Abdullah Amir / Ahmed | MT-02 | `tests/ui/pages/` package owns reusable locators and interactions (including dashboard alerts, transactions, and expired medicines); `logged_in` lives in `tests/ui/conftest.py`; UI tests run offline using vendored Bootstrap assets. |
| MT-05 | Separate CI checks and bound browser jobs | ci, automation | Ahmed / Abdullah Amir | MT-03, MT-04 | Unit and UI suites run in their intended workflows across supported Python versions, on pushes to `main` and pull requests without duplicate runs; browser jobs have timeouts and upload results. |
| MT-06 | Record known defects and finalize test evidence | documentation, quality | Abdullah Amir / Ahmed | MT-03, MT-04, MT-05 | Known app defects and scope notes are documented; final report lists exact commands, counts, limits, and local artifact path without implying remote work. |

## Suggested acceptance checklist

- Run the unit and Selenium suites separately and record their actual counts.
- Keep the starter app's dated-sales behavior unchanged and document the UTC/local
  date mismatch as a known issue for later work.
- Keep the package free of SQLite databases, browser caches, `__pycache__`, and
  credentials.
- Keep credentials, databases, and personal data out of commits.
