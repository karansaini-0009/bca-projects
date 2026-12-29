"""CampusTrack: a dependency-free student and attendance management app."""

from __future__ import annotations

import json
import os
import re
import sqlite3
from datetime import date
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parent
DEFAULT_DATABASE = ROOT / "instance" / "campus_track.sqlite3"
SCHEMA = """
CREATE TABLE IF NOT EXISTS students (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    roll_no TEXT NOT NULL UNIQUE COLLATE NOCASE,
    name TEXT NOT NULL,
    email TEXT,
    course TEXT NOT NULL,
    semester INTEGER NOT NULL CHECK (semester BETWEEN 1 AND 12),
    phone TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS attendance (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    attendance_date TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('Present', 'Absent')),
    UNIQUE(student_id, attendance_date)
);
CREATE INDEX IF NOT EXISTS idx_students_name ON students(name);
CREATE INDEX IF NOT EXISTS idx_attendance_date ON attendance(attendance_date);
"""


def connect_db(database_path: str | Path) -> sqlite3.Connection:
    connection = sqlite3.connect(database_path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


@contextmanager
def db_session(database_path: str | Path):
    """Open a database connection and guarantee commit/rollback and close."""
    connection = connect_db(database_path)
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def initialize_database(database_path: str | Path = DEFAULT_DATABASE) -> None:
    path = Path(database_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with db_session(path) as connection:
        connection.executescript(SCHEMA)


def valid_date(value: str) -> bool:
    """Accept only real calendar dates in the API's documented YYYY-MM-DD format."""
    if not isinstance(value, str) or not re.fullmatch(r"\\d{4}-\\d{2}-\\d{2}", value):
        return False
    try:
        date.fromisoformat(value)
        return True
    except ValueError:
        return False


def validate_student(payload: dict[str, Any]) -> tuple[dict[str, Any], str | None]:
    values = {
        "roll_no": str(payload.get("roll_no", "")).strip(),
        "name": str(payload.get("name", "")).strip(),
        "email": str(payload.get("email", "")).strip(),
        "course": str(payload.get("course", "")).strip(),
        "semester": payload.get("semester", ""),
        "phone": str(payload.get("phone", "")).strip(),
    }
    for field in ("roll_no", "name", "course", "semester"):
        if not str(values[field]).strip():
            return values, f"{field.replace('_', ' ').title()} is required."
    if len(values["roll_no"]) > 30 or len(values["name"]) > 100:
        return values, "Roll number must be at most 30 characters and name at most 100 characters."
    if len(values["course"]) > 80 or len(values["email"]) > 120 or len(values["phone"]) > 20:
        return values, "One or more fields exceed the allowed length."
    if values["email"] and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", values["email"]):
        return values, "Enter a valid email address."
    try:
        semester = int(values["semester"])
    except (TypeError, ValueError):
        return values, "Semester must be a whole number between 1 and 12."
    if not 1 <= semester <= 12:
        return values, "Semester must be between 1 and 12."
    values["semester"] = semester
    return values, None


def create_handler(database_path: str | Path = DEFAULT_DATABASE):
    """Create a request handler bound to one SQLite database path."""
    db_path = Path(database_path)

    class CampusTrackHandler(BaseHTTPRequestHandler):
        server_version = "CampusTrack/1.0"

        def log_message(self, _format: str, *_args: Any) -> None:
            # Keep the local console readable; errors are still returned to clients.
            return

        def send_bytes(self, body: bytes, content_type: str, status: int = 200) -> None:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def send_json(self, data: Any, status: int = 200) -> None:
            body = json.dumps(data, ensure_ascii=False).encode("utf-8")
            self.send_bytes(body, "application/json; charset=utf-8", status)


        def send_error_json(self, message: str, status: int = 400) -> None:
            self.send_json({"error": message}, status)

        def read_json(self) -> dict[str, Any] | None:
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if length < 0 or length > 1_000_000:
                    self.send_error_json("Request body is too large.", 413)
                    return None
                raw = self.rfile.read(length)
                payload = json.loads(raw.decode("utf-8")) if raw else {}
                if not isinstance(payload, dict):
                    self.send_error_json("JSON body must be an object.", 400)
                    return None
                return payload
            except (ValueError, UnicodeDecodeError, json.JSONDecodeError):
                self.send_error_json("Request body must contain valid JSON.", 400)
                return None

        def serve_static(self, filename: str, content_type: str) -> None:
            path = ROOT / "static" / filename
            try:
                body = path.read_bytes()
            except OSError:
                self.send_error_json("Static asset not found.", 404)
                return
            self.send_bytes(body, content_type)

        def do_GET(self) -> None:  # noqa: N802 - BaseHTTPRequestHandler API
            parsed = urlparse(self.path)
            path = parsed.path
            query = parse_qs(parsed.query)

            if path in ("/", "/index.html"):
                try:
                    self.send_bytes((ROOT / "static" / "index.html").read_bytes(), "text/html; charset=utf-8")
                except OSError:
                    self.send_error_json("Application UI is missing.", 500)
                return
            if path == "/style.css":
                self.serve_static("style.css", "text/css; charset=utf-8")
                return
            if path == "/app.js":
                self.serve_static("app.js", "text/javascript; charset=utf-8")
                return
            if not path.startswith("/api/"):
                self.send_error_json("Route not found.", 404)
                return

            try:
                with db_session(db_path) as db:
                    if path == "/api/dashboard":
                        today = date.today().isoformat()
                        total = db.execute("SELECT COUNT(*) FROM students").fetchone()[0]
                        present = db.execute(
                            "SELECT COUNT(*) FROM attendance WHERE attendance_date = ? AND status = 'Present'", (today,)
                        ).fetchone()[0]
                        absent = db.execute(
                            "SELECT COUNT(*) FROM attendance WHERE attendance_date = ? AND status = 'Absent'", (today,)
                        ).fetchone()[0]
                        recent = db.execute(
                            "SELECT id, roll_no, name, course, semester FROM students ORDER BY id DESC LIMIT 5"
                        ).fetchall()
                        self.send_json({"today": today, "total_students": total, "present_today": present,
                                        "absent_today": absent, "recent_students": [dict(row) for row in recent]})
                        return

                    if path == "/api/students":
                        term = query.get("q", [""])[0].strip()
                        if term:
                            pattern = f"%{term}%"
                            rows = db.execute(
                                """SELECT id, roll_no, name, email, course, semester, phone
                                   FROM students WHERE roll_no LIKE ? OR name LIKE ? OR course LIKE ?
                                   ORDER BY name COLLATE NOCASE""", (pattern, pattern, pattern)
                            ).fetchall()
                        else:
                            rows = db.execute(
                                "SELECT id, roll_no, name, email, course, semester, phone FROM students ORDER BY name COLLATE NOCASE"
                            ).fetchall()
                        self.send_json([dict(row) for row in rows])
                        return

                    if path == "/api/attendance":
                        selected_date = query.get("date", [date.today().isoformat()])[0]
                        if not valid_date(selected_date):
                            self.send_error_json("Choose a valid attendance date.")
                            return
                        rows = db.execute(
                            """SELECT s.id, s.roll_no, s.name, s.course, a.status
                               FROM students AS s LEFT JOIN attendance AS a
                                 ON a.student_id = s.id AND a.attendance_date = ?
                               ORDER BY s.name COLLATE NOCASE""", (selected_date,)
                        ).fetchall()
                        self.send_json({"date": selected_date, "students": [dict(row) for row in rows]})
                        return

                    if path == "/api/reports":
                        start_date = query.get("start_date", [date.today().isoformat()])[0]
                        end_date = query.get("end_date", [date.today().isoformat()])[0]
                        if not valid_date(start_date) or not valid_date(end_date) or start_date > end_date:
                            self.send_error_json("Choose a valid date range (start date must not be after end date).")
                            return
                        summary = db.execute(
                            """SELECT attendance_date,
                                      SUM(CASE WHEN status = 'Present' THEN 1 ELSE 0 END) AS present_count,
                                      SUM(CASE WHEN status = 'Absent' THEN 1 ELSE 0 END) AS absent_count
                               FROM attendance WHERE attendance_date BETWEEN ? AND ?
                               GROUP BY attendance_date ORDER BY attendance_date DESC""", (start_date, end_date)
                        ).fetchall()
                        records = db.execute(
                            """SELECT a.attendance_date, a.status, s.roll_no, s.name, s.course
                               FROM attendance AS a JOIN students AS s ON s.id = a.student_id
                               WHERE a.attendance_date BETWEEN ? AND ?
                               ORDER BY a.attendance_date DESC, s.name COLLATE NOCASE""", (start_date, end_date)
                        ).fetchall()
                        self.send_json({"start_date": start_date, "end_date": end_date,
                                        "summary": [dict(row) for row in summary],
                                        "records": [dict(row) for row in records]})
                        return

                    self.send_error_json("API route not found.", 404)
            except sqlite3.Error:
                self.send_error_json("A database error occurred.", 500)

        def do_POST(self) -> None:  # noqa: N802
            path = urlparse(self.path).path
            payload = self.read_json()
            if payload is None:
                return
            if path == "/api/students":
                values, error = validate_student(payload)
                if error:
                    self.send_error_json(error, 400)
                    return
                try:
                    with db_session(db_path) as db:
                        cursor = db.execute(
                            """INSERT INTO students (roll_no, name, email, course, semester, phone)
                               VALUES (?, ?, ?, ?, ?, ?)""",
                            (values["roll_no"], values["name"], values["email"], values["course"],
                             values["semester"], values["phone"])
                        )
                        student_id = cursor.lastrowid
                    self.send_json({"message": "Student created successfully.", "id": student_id}, 201)
                except sqlite3.IntegrityError:
                    self.send_error_json("That roll number is already registered.", 409)
                except sqlite3.Error:
                    self.send_error_json("A database error occurred.", 500)
                return

            if path == "/api/attendance":
                selected_date = str(payload.get("date", ""))
                records = payload.get("records")
                if not valid_date(selected_date):
                    self.send_error_json("Choose a valid attendance date.")
                    return
                if not isinstance(records, list):
                    self.send_error_json("Attendance records must be provided as a list.")
                    return
                validated_records = []
                for record in records:
                    if not isinstance(record, dict):
                        self.send_error_json("Each attendance record must be an object.")
                        return
                    try:
                        student_id = int(record.get("student_id"))
                    except (TypeError, ValueError):
                        self.send_error_json("Each attendance record needs a valid student ID.")
                        return
                    status = record.get("status")
                    if status not in ("Present", "Absent", None):
                        self.send_error_json("Attendance status must be Present, Absent, or null to clear.")
                        return
                    validated_records.append((student_id, status))
                if len({student_id for student_id, _status in validated_records}) != len(validated_records):
                    self.send_error_json("Each student may appear only once in an attendance request.")
                    return
                try:
                    with db_session(db_path) as db:
                        for student_id, _status in validated_records:
                            exists = db.execute("SELECT 1 FROM students WHERE id = ?", (student_id,)).fetchone()
                            if exists is None:
                                self.send_error_json(f"Student {student_id} does not exist.", 404)
                                return
                        for student_id, status in validated_records:
                            if status is None:
                                db.execute(
                                    "DELETE FROM attendance WHERE student_id = ? AND attendance_date = ?",
                                    (student_id, selected_date)
                                )
                            else:
                                db.execute(
                                    """INSERT INTO attendance (student_id, attendance_date, status)
                                       VALUES (?, ?, ?) ON CONFLICT(student_id, attendance_date)
                                       DO UPDATE SET status = excluded.status""",
                                    (student_id, selected_date, status)
                                )
                    self.send_json({"message": "Attendance saved.", "saved": len(validated_records)})
                except sqlite3.Error:
                    self.send_error_json("A database error occurred while saving attendance.", 500)
                return

            self.send_error_json("Route not found.", 404)

        def do_PUT(self) -> None:  # noqa: N802
            match = re.fullmatch(r"/api/students/(\d+)", urlparse(self.path).path)
            if not match:
                self.send_error_json("Route not found.", 404)
                return
            payload = self.read_json()
            if payload is None:
                return
            values, error = validate_student(payload)
            if error:
                self.send_error_json(error, 400)
                return
            student_id = int(match.group(1))
            try:
                with db_session(db_path) as db:
                    cursor = db.execute(
                        """UPDATE students SET roll_no = ?, name = ?, email = ?, course = ?, semester = ?, phone = ?
                           WHERE id = ?""",
                        (values["roll_no"], values["name"], values["email"], values["course"],
                         values["semester"], values["phone"], student_id)
                    )
                    if cursor.rowcount == 0:
                        self.send_error_json("Student not found.", 404)
                        return
                self.send_json({"message": "Student updated successfully."})
            except sqlite3.IntegrityError:
                self.send_error_json("That roll number belongs to another student.", 409)
            except sqlite3.Error:
                self.send_error_json("A database error occurred.", 500)

        def do_DELETE(self) -> None:  # noqa: N802
            match = re.fullmatch(r"/api/students/(\d+)", urlparse(self.path).path)
            if not match:
                self.send_error_json("Route not found.", 404)
                return
            try:
                with db_session(db_path) as db:
                    cursor = db.execute("DELETE FROM students WHERE id = ?", (int(match.group(1)),))
                    if cursor.rowcount == 0:
                        self.send_error_json("Student not found.", 404)
                        return
                self.send_json({"message": "Student and related attendance records deleted."})
            except sqlite3.Error:
                self.send_error_json("A database error occurred.", 500)

    return CampusTrackHandler


def run_server(host: str = "127.0.0.1", port: int = 8000, database_path: str | Path = DEFAULT_DATABASE) -> None:
    initialize_database(database_path)
    server = ThreadingHTTPServer((host, port), create_handler(database_path))
    print(f"CampusTrack is running at http://{host}:{port}")
    print("Press Ctrl+C to stop the server.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down CampusTrack...")
    finally:
        server.server_close()


if __name__ == "__main__":
    run_server(
        host=os.environ.get("CAMPUS_TRACK_HOST", "127.0.0.1"),
        port=int(os.environ.get("CAMPUS_TRACK_PORT", "8000")),
        database_path=os.environ.get("CAMPUS_TRACK_DATABASE", str(DEFAULT_DATABASE)),
    )

