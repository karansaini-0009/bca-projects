import json
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

from server import create_handler, initialize_database


class CampusTrackApiTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database = Path(self.temp_dir.name) / "campus-test.sqlite3"
        initialize_database(self.database)
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), create_handler(self.database))
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.base_url = f"http://127.0.0.1:{self.server.server_port}"

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)
        self.temp_dir.cleanup()

    def request(self, path, method="GET", payload=None):
        body = None if payload is None else json.dumps(payload).encode("utf-8")
        request = urllib.request.Request(
            self.base_url + path,
            data=body,
            method=method,
            headers={"Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(request, timeout=3) as response:
                raw = response.read()
                content_type = response.headers.get("Content-Type", "")
                return response.status, json.loads(raw) if "application/json" in content_type else raw
        except urllib.error.HTTPError as error:
            raw = error.read()
            return error.code, json.loads(raw)

    def student_payload(self, roll_no="BCA001", name="Aarav Sharma"):
        return {
            "roll_no": roll_no,
            "name": name,
            "email": "aarav@example.com",
            "course": "BCA",
            "semester": 6,
            "phone": "9876543210",
        }

    def add_student(self, roll_no="BCA001", name="Aarav Sharma"):
        return self.request("/api/students", "POST", self.student_payload(roll_no, name))

    def test_static_home_page_is_served(self):
        status, body = self.request("/")
        self.assertEqual(status, 200)
        self.assertIn(b"CampusTrack", body)

    def test_dashboard_starts_empty(self):
        status, data = self.request("/api/dashboard")
        self.assertEqual(status, 200)
        self.assertEqual(data["total_students"], 0)

    def test_student_can_be_created_and_searched(self):
        status, created = self.add_student()
        self.assertEqual(status, 201)
        self.assertGreater(created["id"], 0)
        status, students = self.request("/api/students?q=Aarav")
        self.assertEqual(status, 200)
        self.assertEqual(students[0]["name"], "Aarav Sharma")

    def test_duplicate_roll_number_is_rejected_case_insensitively(self):
        self.add_student()
        status, error = self.add_student("bca001", "Another Student")
        self.assertEqual(status, 409)
        self.assertIn("already registered", error["error"])

    def test_invalid_semester_is_rejected(self):
        payload = self.student_payload()
        payload["semester"] = 15
        status, error = self.request("/api/students", "POST", payload)
        self.assertEqual(status, 400)
        self.assertIn("Semester must be between 1 and 12", error["error"])

    def test_student_can_be_updated(self):
        _, created = self.add_student()
        payload = self.student_payload("BCA001", "Aarav Updated")
        status, result = self.request(f"/api/students/{created['id']}", "PUT", payload)
        self.assertEqual(status, 200)
        self.assertIn("updated", result["message"])
        _, students = self.request("/api/students")
        self.assertEqual(students[0]["name"], "Aarav Updated")

    def test_attendance_can_be_saved_updated_and_reported(self):
        _, created = self.add_student()
        student_id = created["id"]
        payload = {"date": "2026-12-27", "records": [{"student_id": student_id, "status": "Present"}]}
        status, result = self.request("/api/attendance", "POST", payload)
        self.assertEqual(status, 200)
        self.assertEqual(result["saved"], 1)

        payload["records"][0]["status"] = "Absent"
        self.request("/api/attendance", "POST", payload)
        status, records = self.request("/api/attendance?date=2026-12-27")
        self.assertEqual(status, 200)
        self.assertEqual(records["students"][0]["status"], "Absent")

        status, report = self.request("/api/reports?start_date=2026-12-27&end_date=2026-12-27")
        self.assertEqual(status, 200)
        self.assertEqual(report["summary"][0]["absent_count"], 1)
        self.assertEqual(len(report["records"]), 1)

    def test_deleting_student_cascades_attendance(self):
        _, created = self.add_student()
        student_id = created["id"]
        self.request("/api/attendance", "POST", {
            "date": "2026-12-27", "records": [{"student_id": student_id, "status": "Present"}]
        })
        status, result = self.request(f"/api/students/{student_id}", "DELETE")
        self.assertEqual(status, 200)
        _, attendance = self.request("/api/attendance?date=2026-12-27")
        self.assertEqual(attendance["students"], [])

    def test_bad_report_date_range_is_rejected(self):
        status, error = self.request("/api/reports?start_date=2026-12-28&end_date=2026-12-27")
        self.assertEqual(status, 400)
        self.assertIn("valid date range", error["error"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
