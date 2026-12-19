"""API regression tests. Each test gets a new, disposable SQLite database."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import db
from app import app


class StudentApiTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        path = patch.object(db, "DB_PATH", str(Path(temp.name) / "test.db"))
        path.start()
        self.addCleanup(path.stop)
        db.init_db()
        self.client = app.test_client()

    def assert_error(self, response, status, message):
        self.assertEqual(response.status_code, status)
        self.assertEqual(response.get_json(), {"data": None, "error": message})

    def test_branch_query(self):
        for branch, count in [("", 5), ("CSE", 2), (" cSe ", 2), ("EEE", 0)]:
            with self.subTest(branch=branch):
                response = self.client.get("/api/students", query_string={"branch": branch})
                rows = response.get_json()["data"]
                self.assertEqual(len(rows), count)
                if branch:
                    self.assertTrue(all(row["branch"] == branch.strip().upper() for row in rows))

    def test_duplicate_create(self):
        body = {"name": "Test", "usn": " 4sf23cs001 "}
        self.assert_error(self.client.post("/api/students", json=body), 409, "USN already exists")
        self.assertEqual(len(self.client.get("/api/students").get_json()["data"]), 5)

    def test_duplicate_update_is_atomic(self):
        url = "/api/students/2"
        original = self.client.get(url).get_json()
        body = {"name": "Changed", "usn": "4sf23cs001"}
        self.assert_error(self.client.put(url, json=body), 409, "USN already exists")
        self.assertEqual(self.client.get(url).get_json(), original)
        body["usn"] = original["data"]["usn"]
        self.assertEqual(self.client.put(url, json=body).status_code, 200)

    def test_partial_update(self):
        url = "/api/students/1"
        original = self.client.get(url).get_json()["data"]
        for semester in (5, None):
            response = self.client.put(url, json={"semester": semester})
            expected = {**original, "semester": semester}
            self.assertEqual(response.get_json()["data"], expected)
            self.assertEqual(self.client.get(url).get_json()["data"], expected)

    def test_invalid_semester(self):
        url = "/api/students/1"
        for value in (0, 9, True, "3", 3.5):
            with self.subTest(value=value):
                response = self.client.put(url, json={"semester": value})
                self.assert_error(response, 400, "semester must be a whole number from 1 to 8")
        self.assertEqual(self.client.get(url).get_json()["data"]["semester"], 3)

    def test_delete_twice(self):
        url = "/api/students/1"
        deleted = self.client.delete(url)
        self.assertEqual(deleted.status_code, 200)
        self.assertEqual(deleted.get_json(), {"data": {"deleted": 1}, "error": None})
        self.assert_error(self.client.delete(url), 404, "Student not found")

    def test_empty_directory_survives_restart(self):
        for row in self.client.get("/api/students").get_json()["data"]:
            self.client.delete(f"/api/students/{row['id']}")
        db.init_db()
        self.assertEqual(self.client.get("/api/students").get_json()["data"], [])

    def test_text_fields_reject_non_strings(self):
        for key, value in [("name", True), ("usn", 123), ("branch", ["CSE"])]:
            with self.subTest(field=key):
                body = {"name": "Test", "usn": "TEST01", key: value}
                self.assertEqual(self.client.post("/api/students", json=body).status_code, 400)
                self.assertEqual(self.client.put("/api/students/1", json=body).status_code, 400)

    def test_out_of_range_id(self):
        url = "/api/students/9223372036854775808"
        for method in ("GET", "PUT", "DELETE"):
            with self.subTest(method=method):
                response = self.client.open(url, method=method, json={"semester": 5})
                self.assertEqual(response.status_code, 404)
                self.assertIsNone(response.get_json()["data"])


if __name__ == "__main__":
    unittest.main()
