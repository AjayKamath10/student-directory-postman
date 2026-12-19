"""Student Directory - a tiny Flask REST API backed by SQLite.

Every response has the same shape:
    success -> {"data": ..., "error": null}
    failure -> {"data": null, "error": "message"}
"""

import logging
import os
import sqlite3

from flask import Flask, jsonify, request
from flask_cors import CORS

from db import close_db, get_db, init_db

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
    branch = (data.get("branch") or "").strip()
    return {
        "name": data["name"].strip(),
        "usn": data["usn"].strip().upper(),
        "branch": branch.upper() if branch else None,
        "semester": data.get("semester"),
    }


def validate_student(student):
    """Return an error message, or None if the student is valid."""
    for field in ("name", "usn", "branch"):
        value = student.get(field)
        if value is not None and not isinstance(value, str):
            return f"{field} must be a string"
        if field != "branch" and (value is None or not value.strip()):
            return f"{field} is required"
    semester = student.get("semester")
    if semester is not None:
        # bool is a subclass of int in Python, so rule it out explicitly
        if isinstance(semester, bool) or not isinstance(semester, int) or not 1 <= semester <= 8:
            return "semester must be a whole number from 1 to 8"
    return None


def find_student(student_id):
    return get_db().execute("SELECT * FROM students WHERE id = ?", (student_id,)).fetchone()


# ---------- request handling ----------

@app.before_request
def check_student_id():
    # Flask accepts integers larger than SQLite's signed 64-bit row IDs.
    if request.view_args and request.view_args.get("student_id", 0) > 2**63 - 1:
        return fail("Student not found", 404)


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
    branch = request.args.get("branch", "").strip()
    db = get_db()
    if branch:
        rows = db.execute(
            "SELECT * FROM students WHERE branch = ? ORDER BY id", (branch.upper(),)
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

    error = validate_student(data)
    if error:
        return fail(error, 400)
    student = clean_student(data)

    db = get_db()
    cursor = db.execute(
        "INSERT INTO students (name, usn, branch, semester) VALUES (?, ?, ?, ?)",
        (student["name"], student["usn"], student["branch"], student["semester"]),
    )
    db.commit()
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
    merged = row_to_dict(row)
    for field in fields:
        if field in data:
            merged[field] = data[field]

    error = validate_student(merged)
    if error:
        return fail(error, 400)
    student = clean_student(merged)

    db = get_db()
    db.execute(
        "UPDATE students SET name = ?, usn = ?, branch = ?, semester = ? WHERE id = ?",
        (student["name"], student["usn"], student["branch"], student["semester"], student_id),
    )
    db.commit()
    return ok(row_to_dict(find_student(student_id)))


@app.delete("/api/students/<int:student_id>")
def delete_student(student_id):
    db = get_db()
    cursor = db.execute("DELETE FROM students WHERE id = ?", (student_id,))
    db.commit()
    if cursor.rowcount == 0:
        return fail("Student not found", 404)
    return ok({"deleted": student_id})


# Let the database enforce uniqueness for both POST and PUT, even with concurrent writes.
@app.errorhandler(sqlite3.IntegrityError)
def handle_constraint_error(error):
    get_db().rollback()
    if str(error) == "UNIQUE constraint failed: students.usn":
        return fail("USN already exists", 409)
    raise error


@app.errorhandler(500)
def internal_error(e):
    return fail("Internal server error", 500)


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
    app.run(port=port)
