"""Database helpers: open a connection, create the table, seed sample data."""

import os
import sqlite3

from flask import g

# The database file lives next to this script: backend/students.db
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "students.db")

SAMPLE_STUDENTS = [
    ("Aarav Sharma", "4SF23CS001", "CSE", 3),
    ("Diya Rao", "4SF23CS002", "CSE", 3),
    ("Kiran Patil", "4SF23IS001", "ISE", 3),
    ("Meera Nair", "4SF23EC001", "ECE", 5),
    ("Rohan Gowda", "4SF23ME001", "ME", 1),
]


def get_db():
    """Return one connection per request (stored on Flask's `g` object)."""
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row  # rows behave like dicts: row["name"]
    return g.db


def close_db(exception=None):
    """Close the connection at the end of every request."""
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    """Create the students table and add sample rows if it is empty."""
    conn = sqlite3.connect(DB_PATH)
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS students (
                id       INTEGER PRIMARY KEY AUTOINCREMENT,
                name     TEXT NOT NULL,
                usn      TEXT NOT NULL CHECK (length(trim(usn)) > 0),
                branch   TEXT,
                semester INTEGER CHECK (semester BETWEEN 1 AND 8)
            )
            """
        )
        invalid_rows = conn.execute(
            "SELECT id FROM students WHERE usn IS NULL OR length(trim(usn)) = 0"
        ).fetchall()
        if invalid_rows:
            ids = ", ".join(str(row[0]) for row in invalid_rows)
            raise RuntimeError(
                f"Cannot initialize USN constraints: students with empty USNs exist "
                f"(IDs: {ids}). Correct these records without deleting them."
            )

        duplicates = conn.execute(
            """
            SELECT UPPER(TRIM(usn)), GROUP_CONCAT(id)
            FROM students
            GROUP BY UPPER(TRIM(usn))
            HAVING COUNT(*) > 1
            """
        ).fetchall()
        if duplicates:
            details = "; ".join(
                f"{usn}: IDs {ids}" for usn, ids in duplicates
            )
            raise RuntimeError(
                "Cannot initialize normalized USN uniqueness because duplicate "
                f"USNs already exist ({details}). Resolve them without deleting "
                "student records."
            )

        conn.execute(
            """
            CREATE UNIQUE INDEX IF NOT EXISTS idx_students_usn_normalized
            ON students (UPPER(TRIM(usn)))
            """
        )
        conn.execute(
            """
            CREATE TRIGGER IF NOT EXISTS students_usn_nonempty_insert
            BEFORE INSERT ON students
            WHEN NEW.usn IS NULL OR length(trim(NEW.usn)) = 0
            BEGIN
                SELECT RAISE(ABORT, 'USN is required');
            END
            """
        )
        conn.execute(
            """
            CREATE TRIGGER IF NOT EXISTS students_usn_nonempty_update
            BEFORE UPDATE OF usn ON students
            WHEN NEW.usn IS NULL OR length(trim(NEW.usn)) = 0
            BEGIN
                SELECT RAISE(ABORT, 'USN is required');
            END
            """
        )

        count = conn.execute("SELECT COUNT(*) FROM students").fetchone()[0]
        if count == 0:
            conn.executemany(
                "INSERT INTO students (name, usn, branch, semester) VALUES (?, ?, ?, ?)",
                SAMPLE_STUDENTS,
            )
            print(f"Seeded {len(SAMPLE_STUDENTS)} sample students.")
        conn.commit()
    finally:
        conn.close()
