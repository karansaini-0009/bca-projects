# SkillShare Ledger

**A small community workshop board where people can offer a skill, discover a practical mini-session, and reserve a seat.** Built with Python's standard library, SQLite, HTML, CSS and vanilla JavaScript.

## Features
- Browse upcoming workshops and search by title, host or category.
- Publish a workshop with a host, category, date, description and seat limit.
- Reserve a seat; the server checks capacity and prevents overbooking.
- Persistent SQLite storage, responsive layout and fictional demo sessions.
- Automated tests for validation, listing, booking and capacity rules.

## Run locally
Requires Python 3.10 or newer. No third-party packages are required.

```bash
python -m unittest discover -s tests -v
python app.py
```
Open **http://127.0.0.1:8000**. The database is created automatically. Three fictional sample sessions are added only when the database is empty.

## Project structure
- `app.py` — HTTP server, JSON API and SQLite data layer.
- `static/` — browser interface and client-side interactions.
- `tests/` — standard-library unit tests.
- `screenshots/` — original interface preview made for this project.

## API overview
- `GET /api/sessions` — list sessions.
- `POST /api/sessions` — create a session (JSON body).
- `POST /api/sessions/{id}/book` — reserve one seat.

## Limitations
This is an educational local prototype, not a production booking service. It has no user accounts, host permissions, cancellation flow, email notifications, payment handling, CSRF protection or deployment hardening. Anyone with access to the local app can publish sessions and reserve seats. The date field is stored as text and is not timezone-normalized. Do not expose it publicly or store personal/sensitive information without adding authentication, validation, privacy controls and operational safeguards.

## Preview
![SkillShare Ledger interface preview](screenshots/home-preview.svg)

**Learning outcomes:** HTTP request handling, REST-style routes, input validation, relational data modeling, SQLite transactions, DOM rendering, responsive CSS and automated testing.
