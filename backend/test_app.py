"""Unit tests for the Student Directory Flask API.

Covers all 15 Postman collection scenarios plus extra edge cases.
Every test runs against a fresh temporary SQLite database so
backend/students.db is never modified.
"""

import os
import sys
import tempfile
import unittest
from unittest.mock import patch

BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

import app as app_module
import db as db_module


class StudentDirectoryAPITestCase(unittest.TestCase):
    """Isolated test suite for Student Directory REST endpoints."""

    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self._temp_db_path = os.path.join(self._tmpdir.name, "test_students.db")
        self._db_patcher = patch.object(db_module, "DB_PATH", self._temp_db_path)
        self._db_patcher.start()

        db_module.init_db()

        self._orig_testing = app_module.app.testing
        self._orig_propagate = app_module.app.config.get("PROPAGATE_EXCEPTIONS")
        app_module.app.testing = True
        self.client = app_module.app.test_client()

    def tearDown(self):
        app_module.app.testing = self._orig_testing
        if self._orig_propagate is None:
            app_module.app.config.pop("PROPAGATE_EXCEPTIONS", None)
        else:
            app_module.app.config["PROPAGATE_EXCEPTIONS"] = self._orig_propagate

        self._db_patcher.stop()
        self._tmpdir.cleanup()

    def _assert_error_response(self, resp, expected_status, expected_error=None):
        self.assertEqual(resp.status_code, expected_status)
        self.assertTrue(resp.is_json)
        body = resp.get_json()
        self.assertIsNone(body["data"])
        self.assertIsInstance(body["error"], str)
        self.assertTrue(len(body["error"].strip()) > 0)
        if expected_error is not None:
            self.assertEqual(body["error"], expected_error)
        return body

    # ---------- 15 Postman collection scenarios ----------

    def test_01_health_check(self):
        resp = self.client.get("/api/health")
        self.assertEqual(resp.status_code, 200)
        body = resp.get_json()
        self.assertIsNone(body["error"])
        self.assertEqual(body["data"], "ok")

    def test_02_list_all_students(self):
        resp = self.client.get("/api/students")
        self.assertEqual(resp.status_code, 200)
        body = resp.get_json()
        self.assertIsNone(body["error"])
        self.assertIsInstance(body["data"], list)
        self.assertEqual(len(body["data"]), len(db_module.SAMPLE_STUDENTS))

    def test_03_list_students_by_branch(self):
        resp = self.client.get("/api/students?branch=CSE")
        self.assertEqual(resp.status_code, 200)
        body = resp.get_json()
        self.assertIsNone(body["error"])
        students = body["data"]
        self.assertEqual(len(students), 2)
        for student in students:
            self.assertEqual(student["branch"], "CSE")

    def test_04_create_student_valid(self):
        payload = {
            "name": "Priya Shetty",
            "usn": "4SF23CS100",
            "branch": "CSE",
            "semester": 3,
        }
        resp = self.client.post("/api/students", json=payload)
        self.assertEqual(resp.status_code, 201)
        body = resp.get_json()
        self.assertIsNone(body["error"])
        student = body["data"]
        self.assertIsInstance(student["id"], int)
        self.assertEqual(student["name"], "Priya Shetty")
        self.assertEqual(student["usn"], "4SF23CS100")
        self.assertEqual(student["branch"], "CSE")
        self.assertEqual(student["semester"], 3)

    def test_05_get_student_by_id(self):
        create_resp = self.client.post(
            "/api/students",
            json={
                "name": "Priya Shetty",
                "usn": "4SF23CS101",
                "branch": "CSE",
                "semester": 3,
            },
        )
        self.assertEqual(create_resp.status_code, 201)
        student_id = create_resp.get_json()["data"]["id"]

        resp = self.client.get(f"/api/students/{student_id}")
        self.assertEqual(resp.status_code, 200)
        body = resp.get_json()
        self.assertIsNone(body["error"])
        self.assertEqual(body["data"]["id"], student_id)
        self.assertEqual(body["data"]["name"], "Priya Shetty")

    def test_06_get_student_not_found(self):
        resp = self.client.get("/api/students/99999")
        self._assert_error_response(resp, 404)

    def test_07_create_student_missing_name(self):
        resp = self.client.post(
            "/api/students",
            json={"usn": "4SF23CS900", "branch": "CSE", "semester": 3},
        )
        self._assert_error_response(resp, 400)

    def test_08_create_student_missing_usn(self):
        resp = self.client.post(
            "/api/students",
            json={"name": "No USN", "branch": "ISE", "semester": 2},
        )
        self._assert_error_response(resp, 400)

    def test_09_create_student_semester_out_of_range(self):
        resp = self.client.post(
            "/api/students",
            json={
                "name": "Too Senior",
                "usn": "4SF23CS901",
                "branch": "ECE",
                "semester": 9,
            },
        )
        self._assert_error_response(resp, 400)

    def test_10_create_student_duplicate_usn(self):
        resp = self.client.post(
            "/api/students",
            json={
                "name": "Copy Cat",
                "usn": "4SF23CS001",
                "branch": "CSE",
                "semester": 3,
            },
        )
        self._assert_error_response(resp, 409, expected_error="USN already exists")

    def test_11_update_student_partial(self):
        resp = self.client.put(
            "/api/students/1",
            json={"branch": "ISE", "semester": 5},
        )
        self.assertEqual(resp.status_code, 200)
        body = resp.get_json()
        self.assertIsNone(body["error"])
        student = body["data"]
        self.assertEqual(student["id"], 1)
        self.assertEqual(student["name"], "Aarav Sharma")
        self.assertEqual(student["usn"], "4SF23CS001")
        self.assertEqual(student["branch"], "ISE")
        self.assertEqual(student["semester"], 5)

    def test_12_update_student_invalid_semester(self):
        resp = self.client.put("/api/students/1", json={"semester": 0})
        self._assert_error_response(resp, 400)

    def test_13_update_student_not_found(self):
        resp = self.client.put("/api/students/99999", json={"name": "Nobody"})
        self._assert_error_response(resp, 404)

    def test_14_delete_student(self):
        resp = self.client.delete("/api/students/1")
        self.assertEqual(resp.status_code, 200)
        body = resp.get_json()
        self.assertIsNone(body["error"])
        self.assertEqual(body["data"], {"deleted": 1})

        follow_up = self.client.get("/api/students/1")
        self._assert_error_response(follow_up, 404)

    def test_15_delete_student_not_found(self):
        resp = self.client.delete("/api/students/99999")
        self._assert_error_response(resp, 404)

    # ---------- Extra edge cases ----------

    def test_branch_filter_lowercase(self):
        resp = self.client.get("/api/students?branch=cse")
        self.assertEqual(resp.status_code, 200)
        body = resp.get_json()
        self.assertIsNone(body["error"])
        students = body["data"]
        self.assertEqual(len(students), 2)
        self.assertTrue(all(s["branch"] == "CSE" for s in students))

    def test_branch_filter_whitespace(self):
        resp = self.client.get("/api/students?branch=  cse  ")
        self.assertEqual(resp.status_code, 200)
        body = resp.get_json()
        self.assertIsNone(body["error"])
        students = body["data"]
        self.assertEqual(len(students), 2)
        self.assertTrue(all(s["branch"] == "CSE" for s in students))

    def test_branch_filter_empty(self):
        resp = self.client.get("/api/students?branch=")
        self.assertEqual(resp.status_code, 200)
        body = resp.get_json()
        self.assertIsNone(body["error"])
        self.assertEqual(len(body["data"]), len(db_module.SAMPLE_STUDENTS))

    def test_branch_filter_nonexistent(self):
        resp = self.client.get("/api/students?branch=UNKNOWN")
        self.assertEqual(resp.status_code, 200)
        body = resp.get_json()
        self.assertIsNone(body["error"])
        self.assertEqual(body["data"], [])

    def test_update_student_duplicate_usn(self):
        # Student 1 has USN 4SF23CS001; updating student 2 to that USN should return 409
        resp = self.client.put("/api/students/2", json={"usn": "4SF23CS001"})
        self._assert_error_response(resp, 409, expected_error="USN already exists")

    def test_global_500_json_handler(self):
        app_module.app.testing = False
        app_module.app.config["PROPAGATE_EXCEPTIONS"] = False

        with patch.object(app_module, "get_db", side_effect=RuntimeError("boom")):
            resp = self.client.get("/api/students")

        self._assert_error_response(resp, 500)

    def test_unknown_route_returns_404_json(self):
        resp = self.client.get("/api/does-not-exist")
        self._assert_error_response(resp, 404)

    def test_wrong_method_returns_405_json(self):
        resp = self.client.post("/api/health")
        self._assert_error_response(resp, 405)


if __name__ == "__main__":
    unittest.main()
