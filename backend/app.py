"""Student Directory - a tiny Flask REST API backed by SQLite.

Every response has the same shape:
    success -> {"data": ..., "error": null}
    failure -> {"data": null, "error": "message"}
"""

import logging
import os
import re
import sqlite3

from flask import Flask, jsonify, request
from flask_cors import CORS

from db import close_db, get_db, init_db

# Turn on the deliberate classroom bugs with:  DEMO_BUGS=1  (see DEBUG_EXERCISES.md)
DEMO_BUGS = os.environ.get("DEMO_BUGS") == "1"
USN_PATTERN = re.compile(r"^[0-9][A-Z]{2}[0-9]{2}[A-Z]{2}[0-9]{3,6}$")
USN_FORMAT_ERROR = (
    "USN format is invalid. Use 4SF23CS001: 1 digit, 2 letters, "
    "2 digits, 2 letters, and 3 to 6 digits."
)

app = Flask(__name__)

# Only the React dev server is allowed to call this API from a browser.
CORS(app, origins=["http://localhost:5173"])

# Close the database connection after every request.
app.teardown_appcontext(close_db)

# Hide Flask's default request log; we print our own, shorter one below.
logging.getLogger("werkzeug").setLevel(logging.ERROR)


# ---------- helpers ----------

def ok(data, status=200):
    return jsonify({"data": data, "error": None}), status


def fail(message, status):
    return jsonify({"data": None, "error": message}), status


def row_to_dict(row):
    """Convert a sqlite3.Row into a normal dict so jsonify can handle it."""
    return dict(row)


def clean_student(data):
    """Pick out the fields we care about and tidy them up."""
    branch = str(data.get("branch") or "").strip()
    usn = data.get("usn")
    return {
        "name": str(data.get("name") or "").strip(),
        "usn": str(usn or "").strip().upper(),
        "branch": branch.upper() if branch else None,
        "semester": data.get("semester"),
    }


def validate_student(student):
    """Return an error message, or None if the student is valid."""
    if not student["name"]:
        return "name is required"
    if not student["usn"]:
        return "USN is required"
    if not USN_PATTERN.fullmatch(student["usn"]):
        return USN_FORMAT_ERROR
    semester = student["semester"]
    if semester is not None:
        # bool is a subclass of int in Python, so rule it out explicitly
        if isinstance(semester, bool) or not isinstance(semester, int) or not 1 <= semester <= 8:
            return "semester must be a whole number from 1 to 8"
    return None


def usn_exists(db, usn, exclude_student_id=None):
    query = "SELECT 1 FROM students WHERE UPPER(TRIM(usn)) = ?"
    params = [usn]
    if exclude_student_id is not None:
        query += " AND id != ?"
        params.append(exclude_student_id)
    return db.execute(query, params).fetchone() is not None


def find_student(student_id):
    return get_db().execute("SELECT * FROM students WHERE id = ?", (student_id,)).fetchone()


# ---------- request logging ----------

@app.after_request
def log_request(response):
    path = request.full_path.rstrip("?")  # include ?branch=... when present
    print(f"{request.method} {path} -> {response.status_code}", flush=True)
    return response


# ---------- routes ----------

@app.get("/api/health")
def health():
    return ok("ok")


@app.get("/api/students")
def list_students():
    branch = (request.args.get("branch") or "").strip().upper()
    db = get_db()
    if branch:
        rows = db.execute(
            """
            SELECT * FROM students
            WHERE UPPER(TRIM(COALESCE(branch, ''))) = ?
            ORDER BY id
            """,
            (branch,),
        ).fetchall()
    else:
        rows = db.execute("SELECT * FROM students ORDER BY id").fetchall()
    return ok([row_to_dict(r) for r in rows])


@app.get("/api/students/<int:student_id>")
def get_student(student_id):
    row = find_student(student_id)
    if row is None:
        return fail("Student not found", 404)
    return ok(row_to_dict(row))


@app.post("/api/students")
def create_student():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return fail("Request body must be a JSON object", 400)

    student = clean_student(data)
    error = validate_student(student)
    if error:
        return fail(error, 400)

    db = get_db()
    if usn_exists(db, student["usn"]):
        return fail("USN already exists", 409)
    try:
        cursor = db.execute(
            "INSERT INTO students (name, usn, branch, semester) VALUES (?, ?, ?, ?)",
            (student["name"], student["usn"], student["branch"], student["semester"]),
        )
        db.commit()
    except sqlite3.IntegrityError:
        db.rollback()
        if usn_exists(db, student["usn"]):
            return fail("USN already exists", 409)
        raise
    return ok(row_to_dict(find_student(cursor.lastrowid)), 201)


@app.put("/api/students/<int:student_id>")
def update_student(student_id):
    row = find_student(student_id)
    if row is None:
        return fail("Student not found", 404)

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return fail("Request body must be a JSON object", 400)

    # Start from the saved student and overwrite only the fields that were sent.
    fields = ["name", "usn", "branch", "semester"]
    if DEMO_BUGS:
        fields = ["name", "usn", "branch"]  # DEMO BUG 1: semester is never copied
    merged = row_to_dict(row)
    for field in fields:
        if field in data:
            merged[field] = data[field]

    student = clean_student(merged)
    error = validate_student(student)
    if error:
        return fail(error, 400)

    db = get_db()
    if usn_exists(db, student["usn"], exclude_student_id=student_id):
        return fail("USN already exists", 409)
    try:
        db.execute(
            "UPDATE students SET name = ?, usn = ?, branch = ?, semester = ? WHERE id = ?",
            (student["name"], student["usn"], student["branch"], student["semester"], student_id),
        )
        db.commit()
    except sqlite3.IntegrityError:
        db.rollback()
        if usn_exists(db, student["usn"], exclude_student_id=student_id):
            return fail("USN already exists", 409)
        raise
    return ok(row_to_dict(find_student(student_id)))


@app.delete("/api/students/<int:student_id>")
def delete_student(student_id):
    db = get_db()
    cursor = db.execute("DELETE FROM students WHERE id = ?", (student_id,))
    db.commit()
    if cursor.rowcount == 0 and not DEMO_BUGS:  # DEMO BUG 3: skips the 404 check
        return fail("Student not found", 404)
    return ok({"deleted": student_id})


# Unknown URLs and wrong HTTP methods also get a JSON answer.
@app.errorhandler(404)
def not_found(e):
    return fail("Endpoint not found", 404)


@app.errorhandler(405)
def method_not_allowed(e):
    return fail("Method not allowed", 405)


if __name__ == "__main__":
    init_db()
    port = int(os.environ.get("PORT", 5000))
    print(f"Student Directory API running on http://localhost:{port}")
    if DEMO_BUGS:
        print("DEMO_BUGS is ON - deliberate bugs are active!")
    app.run(port=port)
