import os
import sqlite3
import tempfile
import unittest

import app as app_module
import db


class UsnValidationTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.temp_dir.name, "students.db")
        self.original_db_path = db.DB_PATH
        db.DB_PATH = self.db_path

        conn = sqlite3.connect(self.db_path)
        conn.execute(
            """
            CREATE TABLE students (
                id       INTEGER PRIMARY KEY AUTOINCREMENT,
                name     TEXT NOT NULL,
                usn      TEXT NOT NULL UNIQUE,
                branch   TEXT,
                semester INTEGER CHECK (semester BETWEEN 1 AND 8)
            )
            """
        )
        conn.executemany(
            "INSERT INTO students (name, usn, branch, semester) VALUES (?, ?, ?, ?)",
            [
                ("Aarav Sharma", "4SF23CS001", "CSE", 3),
                ("Kiran Patil", "4SF23IS001", "ISE", 3),
            ],
        )
        conn.commit()
        conn.close()

        db.init_db()
        self.client = app_module.app.test_client()

    def tearDown(self):
        db.DB_PATH = self.original_db_path
        self.temp_dir.cleanup()

    def test_create_normalizes_valid_usn_and_rejects_case_space_duplicate(self):
        response = self.client.post(
            "/api/students",
            json={"name": "New Student", "usn": "  4sf23cs010  "},
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.get_json()["data"]["usn"], "4SF23CS010")

        duplicate = self.client.post(
            "/api/students",
            json={"name": "Duplicate", "usn": " 4sf23cs001 "},
        )
        self.assertEqual(duplicate.status_code, 409)
        self.assertEqual(duplicate.get_json()["error"], "USN already exists")

    def test_create_rejects_missing_empty_and_invalid_usn(self):
        for payload in (
            {"name": "Missing USN"},
            {"name": "Empty USN", "usn": "  "},
            {"name": "Null USN", "usn": None},
        ):
            with self.subTest(payload=payload):
                response = self.client.post("/api/students", json=payload)
                self.assertEqual(response.status_code, 400)
                self.assertEqual(response.get_json()["error"], "USN is required")

        response = self.client.post(
            "/api/students",
            json={"name": "Invalid USN", "usn": "not-a-usn"},
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("USN format is invalid", response.get_json()["error"])

    def test_update_allows_unchanged_usn_and_validates_replacements(self):
        unchanged = self.client.put(
            "/api/students/1",
            json={"name": "Aarav Updated"},
        )
        self.assertEqual(unchanged.status_code, 200)
        self.assertEqual(unchanged.get_json()["data"]["usn"], "4SF23CS001")

        duplicate = self.client.put(
            "/api/students/1",
            json={"usn": " 4sf23is001 "},
        )
        self.assertEqual(duplicate.status_code, 409)

        replacement = self.client.put(
            "/api/students/1",
            json={"usn": " 4sf23cs012 "},
        )
        self.assertEqual(replacement.status_code, 200)
        self.assertEqual(replacement.get_json()["data"]["usn"], "4SF23CS012")

    def test_migration_preserves_rows_and_database_blocks_invalid_usns(self):
        conn = sqlite3.connect(self.db_path)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM students").fetchone()[0], 2)

        with self.assertRaises(sqlite3.IntegrityError):
            conn.execute(
                "INSERT INTO students (name, usn) VALUES (?, ?)",
                ("Blank USN", "   "),
            )
        with self.assertRaises(sqlite3.IntegrityError):
            conn.execute(
                "INSERT INTO students (name, usn) VALUES (?, ?)",
                ("Duplicate USN", " 4sf23cs001 "),
            )
        conn.close()

    def test_migration_refuses_normalized_duplicates_without_deleting_rows(self):
        conn = sqlite3.connect(self.db_path)
        conn.execute("DROP INDEX idx_students_usn_normalized")
        conn.execute(
            "INSERT INTO students (name, usn) VALUES (?, ?)",
            ("Duplicate legacy row", " 4sf23cs001 "),
        )
        conn.commit()
        conn.close()

        with self.assertRaisesRegex(RuntimeError, "duplicate USNs already exist"):
            db.init_db()

        conn = sqlite3.connect(self.db_path)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM students").fetchone()[0], 3)
        conn.close()


if __name__ == "__main__":
    unittest.main()
