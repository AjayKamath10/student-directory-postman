# Repository Change Record

This file documents the source changes made during the repository audit.

## `backend/app.py`

### Added

- **Line 10:** `import sqlite3`
  - Added to catch SQLite integrity violations and map duplicate USNs to controlled API responses.
- **Line 19:** `ALLOWED_BRANCHES = {"CSE", "ISE", "ECE", "EEE", "ME", "CV"}`
  - Defines the branch codes accepted by filtering and student validation.
- **Lines 43-49:** the `row_to_dict` normalization block:
  ```python
  result = dict(row)
  branch = result.get("branch")
  if branch is not None:
      normalized = str(branch).strip().upper()
      result["branch"] = normalized or None
  return result
  ```
  - Normalizes branch values in API responses when source database values have inconsistent case or surrounding whitespace.
- **Lines 67-68:** branch allow-list validation:
  ```python
  if student["branch"] is not None and student["branch"] not in ALLOWED_BRANCHES:
      return "branch must be one of " + ", ".join(sorted(ALLOWED_BRANCHES))
  ```
  - Rejects unsupported branch values.
- **Lines 102-106:** query-parameter branch handling and validation:
  ```python
  branch_param = request.args.get("branch")
  branch = str(branch_param).strip().upper() if branch_param is not None else ""
  db = get_db()
  if branch and branch not in ALLOWED_BRANCHES:
      return fail("branch must be one of " + ", ".join(sorted(ALLOWED_BRANCHES)), 400)
  ```
  - Reads GET query parameters, normalizes the value, and rejects invalid non-empty values.
- **Lines 108-114:** normalized SQL matching:
  ```python
  rows = db.execute(
      """
      SELECT * FROM students
      WHERE UPPER(TRIM(branch)) = ?
      ORDER BY id
      """,
      (branch,),
  ).fetchall()
  ```
  - Handles case and surrounding whitespace in stored branch values.
- **Lines 141-153:** create-insert `try`/`except sqlite3.IntegrityError` handling:
  ```python
  try:
      cursor = db.execute(
          "INSERT INTO students (name, usn, branch, semester) VALUES (?, ?, ?, ?)",
          (student["name"], student["usn"], student["branch"], student["semester"]),
      )
  except sqlite3.IntegrityError as exc:
      db.rollback()
      if "students.usn" in str(exc):
          return fail("USN already exists", 409)
      return fail("Student could not be created", 400)
  ```
  - Maps duplicate USNs and other integrity failures to JSON 409/400 responses instead of unhandled 500 responses.
- **Lines 180-192:** equivalent update `try`/`except sqlite3.IntegrityError` handling:
  - Maps duplicate or otherwise-invalid update attempts to controlled JSON responses.

### Removed

- Removed `return dict(row)` as the complete `row_to_dict` implementation.
  - Replaced it with normalization logic so the function can return a dict and consistently format branch values.
- Removed the create route's direct, unguarded `db.execute(...)` block.
  - Replaced it with integrity-aware handling.
- Removed the update route's direct, unguarded `db.execute(...)` block.
  - Replaced it with integrity-aware handling.
- In `list_students`, removed:
  ```python
  branch = request.form.get("branch")
  ```
  - This read GET/POST form data rather than URL query parameters.
- Removed the previous filter SQL:
  ```python
  "SELECT * FROM students WHERE branch = ? ORDER BY id", (branch.upper(),)
  ```
  - Replaced it with normalized database matching.

### Why

- The branch filter did not work because `request.form` is not used to read `GET ?branch=...` parameters.
- Normalization supports case-insensitive and whitespace-tolerant filtering.
- Empty values naturally fall through to the all-students query.
- Invalid non-empty branches receive a controlled 400 response.
- SQLite integrity errors now produce useful, consistent API errors.

No existing `DEMO_BUGS` update/delete exercise branches were removed or altered.

## `frontend/src/api/studentsApi.js`

### Removed

```javascript
const query = branch ? `?branch=${encodeURIComponent(branch)}` : "";
```

This passed potentially untrimmed or mixed-case branch values directly to the URL.

### Added

```javascript
const normalizedBranch = typeof branch === "string" ? branch.trim().toUpperCase() : "";
const query = normalizedBranch ? `?branch=${encodeURIComponent(normalizedBranch)}` : "";
```

- Ensures `getStudents` trims and uppercases string branch values.
- Omits the query parameter for empty/whitespace-only values.
- Keeps URL encoding for the resulting branch parameter.

### Why

- The frontend and backend now apply the same normalization, while the backend remains independently tolerant for direct Postman/API calls.

## `README.md`

### Removed

- GET students error column `-`
- PUT student error column `400, 404`

### Added

- GET students error entry changed to `400 invalid branch`.
- PUT error entry changed to `400, 404, 409`.
- The POST row was not changed.
- Added branch rules:
  - Optional values are restricted to `CSE`, `ISE`, `ECE`, `EEE`, `ME`, or `CV`.
  - Filtering is case-insensitive and ignores surrounding whitespace.
  - Empty/whitespace-only query values reset the filter.

### Why

- Keeps the API reference aligned with implemented validation and error behavior.

## `frontend/index.html`

No changes were made to this file. It was tagged in the request, but the audit and fix did not require an edit.

## `changes.md`

This file was added to record the changed files, exact removals/additions, and reasons.
