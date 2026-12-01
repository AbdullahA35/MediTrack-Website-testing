# Known Issues and Scope Notes

These are observed starter-app behaviors documented for scope clarity. They remain
unchanged to keep the testing work focused on unit and Selenium UI testing.

| Area | Current behavior | Notes |
|---|---|---|
| Stock updates | Zero and negative quantities can create meaningless transactions or change stock in the wrong direction when submitted outside normal UI constraints. | Observed in `app.py` (`update_stock`) |
| Medicine creation | Negative quantities/prices are accepted server-side; malformed numeric and expiry-date inputs can raise parsing errors. | Observed in `app.py` (`add_medicine`) |
| Sales | Non-numeric quantities can raise parsing errors, negative sale prices are accepted, and expired stock can be sold. | Observed in `app.py` (`sell_medicine`) |
| Today's sales | Sale timestamps are stored as UTC-naive values, but "today's sales" compares their UTC date with the server's local date. Sales made shortly after local midnight may be omitted from the daily total in non-UTC time zones. | Out of testing scope |
| Registration | Blank usernames and malformed email addresses are accepted by server-side validation. | Observed in `app.py` (`signup`) |
