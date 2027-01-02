# BCA Projects — Small builds. Real workflows. Working code.

A growing portfolio of practical projects built to solve recognisable problems — not just fill a repository with unfinished demos.

**Every project is designed to be runnable, documented and testable.** Each release includes source code, setup instructions, original interface visuals and tests where practical.

---

## Project 01 · CampusTrack

### A clear record of every student, every day.

> Roll call takes a minute. Finding the record should take even less.

CampusTrack brings student registration, daily attendance and date-range reporting into one simple local-first web application. It uses Python and SQLite, so there is no database server or third-party Python package to install.

![CampusTrack dashboard preview](projects/campus-track/screenshots/dashboard.svg)

**[Explore CampusTrack: source, screenshots and setup guide](projects/campus-track/README.md)**

- Create, search, edit and remove student records.
- Mark daily Present/Absent status without duplicate date entries.
- Review attendance totals and individual records across a date range.
- Store data locally in SQLite; run with `python server.py`.
- Sixteen integration tests cover the main backend workflows, including strict date validation, attendance clearing and invalid requests. GitHub Actions checks Python 3.10–3.13 and JavaScript syntax.

---

### CampusTrack 2.0 — Smart QR Attendance

The next CampusTrack iteration is moving toward rotating classroom QR attendance: teachers open a time-limited session, the smartboard QR refreshes every 20 seconds, and students scan using their normal phone camera. Read the [v2 implementation specification](projects/campus-track/CAMPUS_TRACK_2_SPEC.md) for the workflow, architecture, security trade-offs and pilot milestones.

---

## Project 02 · SkillShare Ledger

### Small skills. Big possibilities.

A community workshop board where people can publish beginner-friendly sessions, discover practical skills and reserve seats. SkillShare Ledger pairs a lightweight Python HTTP/JSON backend with SQLite and a responsive browser interface—without third-party Python dependencies.

![SkillShare Ledger preview](projects/skillshare-ledger/screenshots/home-preview.svg)

**[Explore SkillShare Ledger: source, preview and setup guide](projects/skillshare-ledger/README.md)**

- Browse and search workshops by title, host or category.
- Publish a workshop with a date, description and seat limit.
- Reserve seats with server-side capacity checks to prevent overbooking.
- Store sessions persistently in SQLite and load fictional demo records on first run.
- Eight automated unit tests cover creation, validation, booking, missing records and capacity rules.

---

## Project 03 · PantryPilot

### Your stock, in good shape.

A local-first inventory desk for a small shop, club room or shared pantry. Track quantities, search items, spot low stock and adjust counts with server-side validation. Built with Python's standard library and SQLite.

![PantryPilot interface preview](projects/pantry-pilot/screenshots/dashboard-preview.svg)

**[Explore PantryPilot: source, preview and setup guide](projects/pantry-pilot/README.md)**

- Add and search inventory by name or category.
- Set minimum stock levels and flag items that need attention.
- Adjust quantities while preventing negative stock and duplicate item names.
- Five automated tests cover searching, duplicate handling, stock adjustment, validation and missing items.

---

## The release rhythm

New projects are added as the portfolio grows. The goal is consistency with quality: each project should work, explain itself clearly and give a reviewer something real to try.
