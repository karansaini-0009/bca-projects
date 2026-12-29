# CampusTrack — A clear record of every student, every day.

> **Roll call takes a minute. Finding the record should take even less.**

CampusTrack is a local-first student and attendance manager built as a complete BCA portfolio project. It replaces scattered class lists with one clean workflow: register a student, mark the day's attendance, and review the history whenever it is needed.

**No spreadsheet maze. No database server to configure. No third-party Python packages.** Just Python, SQLite and a focused web interface.

---

## CampusTrack 2.0 — Smart QR Attendance

The next iteration adds teacher-controlled classroom attendance using a rotating QR code on a smartboard or projector. The agreed starting settings are a **10-minute attendance window** and **QR refresh every 20 seconds**. Students scan with their phone's normal camera; when already signed in, opening the CampusTrack link submits attendance automatically.

The v2 implementation specification, token design, security model, limitations and pilot acceptance criteria are documented in [CampusTrack 2.0 specification](CAMPUS_TRACK_2_SPEC.md). QR rotation reduces the usefulness of old screenshots, but a currently valid QR can still be forwarded; the design therefore includes account/device checks, class-enrolment validation and duplicate prevention. QR alone cannot prove physical presence.

The original local SQLite project below remains available as CampusTrack 1.0 while the v2 prototype is developed separately.

---

## See it in action

These original interface previews were created locally for this project using fictional student records. They are not downloaded stock images or internet screenshots.

### 1. One glance at the whole class

The dashboard puts the total roster and today's present/absent counts first, then keeps recently added students and common actions close at hand.

![CampusTrack dashboard](screenshots/dashboard.svg)

### 2. A student directory that stays organised

Add, search, edit or remove records. Search by name, roll number or course, while validation and case-insensitive unique roll numbers help prevent messy duplicates.

![CampusTrack student directory](screenshots/students.svg)

### 3. Attendance without the paper register

Choose a date and record each student's status. Saving attendance again for the same date updates that student's entry instead of creating a duplicate.

![CampusTrack daily attendance](screenshots/attendance.svg)

### 4. Turn daily marks into a useful history

Select a date range to see daily present/absent totals and the individual student records behind those numbers.

![CampusTrack attendance reports](screenshots/reports.svg)

---

## What makes CampusTrack useful

| Feature | What it does for the person using it |
| --- | --- |
| **At-a-glance dashboard** | Shows roster size and today's attendance counts without opening multiple pages. |
| **Student directory** | Keeps roll number, name, email, course, semester and phone in one searchable record. |
| **Safe record validation** | Checks required fields, semester range, email format and duplicate roll numbers. |
| **Daily attendance** | Marks Present or Absent for a selected date and safely updates an existing daily mark. |
| **Date-range reports** | Combines daily totals with student-level attendance details for quick review. |
| **Local SQLite storage** | Creates its database automatically and keeps records on the machine running it. |
| **Responsive interface** | Keeps the main workflows usable on desktop and smaller screens. |
| **JSON API + automated tests** | Separates the interface from the backend and makes key workflows testable. |

## Run it locally

### Requirements
- Python 3.10 or newer
- A modern web browser
- No `pip install`, Node.js or separate database server required

### Start CampusTrack

```bash
git clone https://github.com/karansaini-0009/bca-projects.git
cd bca-projects/projects/campus-track
python server.py
```

Open **http://127.0.0.1:8000** in your browser. CampusTrack creates `instance/campus_track.sqlite3` automatically the first time it runs. Stop it with `Ctrl+C`.

On Windows, `py server.py` also works when the Python launcher is installed. On macOS/Linux, use `python3 server.py` if `python` points to another version.

## Verify the project

```bash
python -m unittest discover -s tests -v
```

The 16 integration tests start a temporary local HTTP server and use a temporary SQLite database. They cover the home page, dashboard, student creation/search/update, duplicate and invalid input handling, attendance save/update/clearing, reporting, deletion, strict date validation, malformed JSON and invalid attendance requests. GitHub Actions runs the Python suite on Python 3.10–3.13 and checks frontend JavaScript syntax with Node.js.

## How it is built

| Layer | Implementation |
| --- | --- |
| Backend | Python standard library — `http.server`, `json`, `sqlite3` |
| Database | SQLite with foreign keys, indexes and uniqueness constraints |
| Frontend | HTML5, CSS3 and vanilla JavaScript |
| Communication | JSON API over HTTP |
| Tests | Python `unittest` and `urllib` |

### API overview

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `GET` | `/api/dashboard` | Dashboard totals and recently added students |
| `GET` | `/api/students?q=...` | List or search students |
| `POST` | `/api/students` | Create a student |
| `PUT` | `/api/students/{id}` | Update a student |
| `DELETE` | `/api/students/{id}` | Delete a student and related attendance |
| `GET` | `/api/attendance?date=YYYY-MM-DD` | Get a class attendance list for a date |
| `POST` | `/api/attendance` | Save or update attendance |
| `GET` | `/api/reports?start_date=...&end_date=...` | Get summaries and individual records |

## Data and deployment note

CampusTrack is designed for learning, local demonstration and portfolio review. The built-in Python HTTP server is **not** a hardened production server. It has no user authentication or role-based access. Keep it bound to localhost, use fictional/demo data while presenting it, and do not expose it directly to the public internet or store sensitive real student records. A production deployment would need a production-grade server, authentication, authorization, HTTPS and a secure backup process.

## Why this project belongs in a portfolio

CampusTrack demonstrates more than a static page: it connects a responsive interface to a Python backend, persists information in a relational database, validates real input, enforces database rules, exposes a JSON API and tests complete workflows. It is small enough to understand, but complete enough to run, explore and extend.

**CampusTrack — less time chasing attendance, more time knowing where the class stands.**

## License
MIT. See [LICENSE](LICENSE).
