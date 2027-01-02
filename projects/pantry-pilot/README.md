# PantryPilot — Inventory made clear

PantryPilot is a compact local inventory desk for a small shop, club room or shared pantry. It turns the everyday question “do we have enough?” into a searchable stock list with clear low-stock signals and one-click quantity adjustments.

## Features
- Add inventory items with category, quantity, unit and minimum threshold.
- Search item names and categories instantly.
- Adjust stock up or down with server-side validation; stock cannot become negative.
- See low-stock counts and per-item status.
- Persist records in SQLite; no third-party runtime packages.
- Responsive browser interface and JSON API.

## Run locally
Requires Python 3.10 or newer.
```bash
python app.py
```
Open http://127.0.0.1:8000. The SQLite database `pantry.sqlite3` is created beside `app.py` on first run. Start with an empty inventory and add your own sample items.

## Tests
```bash
python -m unittest discover -s tests -v
```
The tests use temporary databases and do not modify your working inventory.

## API
- `GET /api/items?q=term` — list/search items and return counts.
- `POST /api/items` — JSON `{ "name": "Rice", "category": "Grains", "quantity": 5, "minimum": 2, "unit": "kg" }`.
- `POST /api/items/{id}/adjust` — JSON `{ "delta": -1 }` or a positive adjustment.

## Project structure
```text
app.py
static/index.html
static/style.css
static/app.js
tests/test_app.py
```

## Limitations
This is a single-user local learning project, not a multi-user stock-control service. It has no login, supplier orders, audit history, barcode scanning, backups or deployment hardening. Do not expose it directly to the public internet or use it as the only record for a business. Concurrent updates are serialized within this process; there is no cross-process coordination.

## Interface preview
The screenshot-style preview in `screenshots/dashboard-preview.svg` is an original design mock based on the app's interface and fictional inventory values; it is not a captured browser screenshot.
