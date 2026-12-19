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
    """Seed a newly created table once. An intentionally empty directory stays empty."""
    conn = sqlite3.connect(DB_PATH)
    existing_table = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'students'"
    ).fetchone()
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS students (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            name     TEXT NOT NULL,
            usn      TEXT NOT NULL UNIQUE,
            branch   TEXT,
            semester INTEGER CHECK (semester BETWEEN 1 AND 8)
        )
        """
    )
    if existing_table is None:
        conn.executemany(
            "INSERT INTO students (name, usn, branch, semester) VALUES (?, ?, ?, ?)",
            SAMPLE_STUDENTS,
        )
        print(f"Seeded {len(SAMPLE_STUDENTS)} sample students.")
    conn.commit()
    conn.close()
