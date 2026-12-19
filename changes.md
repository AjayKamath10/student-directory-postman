# Repository Change Record

This record describes the fixes committed to `main`.

## Commit summary

- `caa46e6` - fixed branch-filter normalization.
- `277b99b` - handled SQLite integrity conflicts.
- `9e164ee` - documented branch-filter and conflict behavior.

## `backend/app.py`

### Commit `caa46e6`: branch filtering and normalization

#### Added

- `import sqlite3`
- `ALLOWED_BRANCHES = {"CSE", "ISE", "ECE", "EEE", "ME", "CV"}`
- Branch allow-list validation in `validate_student`.
- Branch normalization in `row_to_dict`.
- Query-string handling in `list_students`:
  ```python
  branch_param = request.args.get("branch")
  branch = str(branch_param).strip().upper() if branch_param is not None else ""
  ```
- Invalid-branch handling:
  ```python
  if branch and branch not in ALLOWED_BRANCHES:
      return fail("branch must be one of " + ", ".join(sorted(ALLOWED_BRANCHES)), 400)
  ```
- Case-insensitive, whitespace-tolerant SQL filtering:
  ```sql
  WHERE UPPER(TRIM(branch)) = ?
  ```

#### Removed or replaced

- Removed:
  ```python
  branch = request.form.get("branch")
  ```
- Replaced the exact-match SQL:
  ```python
  "SELECT * FROM students WHERE branch = ? ORDER BY id", (branch.upper(),)
  ```
  with normalized `UPPER(TRIM(branch))` matching.

#### Why

`request.form` does not read URL query parameters for a GET request, so
`GET /api/students?branch=CSE` did not reach the filter logic correctly. The
new code reads `request.args`, normalizes the requested value, validates it,
and compares it against normalized database values.

An empty or whitespace-only branch is treated as no filter and returns all
students. Lowercase and padded values are supported. Unsupported non-empty
branch values return 400.

### Commit `277b99b`: SQLite integrity handling

#### Added

- Wrapped create and update database writes in `try/except
  sqlite3.IntegrityError`.
- Called `db.rollback()` after integrity failures.
- Returned `409` with `{"data": null, "error": "USN already exists"}` when
  the integrity error identifies `students.usn`.
- Returned controlled `400` JSON responses for other integrity failures.

Create and update both use the same conflict-response pattern:

```python
except sqlite3.IntegrityError as exc:
    db.rollback()
    if "students.usn" in str(exc):
        return fail("USN already exists", 409)
    return fail("Student could not be created", 400)
```

The update variant uses `"Student could not be updated"` for its generic
400 response.

#### Removed or replaced

- Replaced unguarded create and update `db.execute(...)` calls with
  integrity-aware write blocks.
- Replaced uncaught SQLite integrity exceptions that could become 500
  responses with controlled JSON error responses.

#### Why

The USN column is unique. Duplicate create or update attempts previously
propagate as SQLite integrity errors instead of producing an expected conflict
response.

### Response normalization

`row_to_dict` was updated to normalize non-null branch values to trimmed
uppercase and convert an empty normalized value to `null`.

Previously:

```python
return dict(row)
```

This could expose inconsistent branch formatting from legacy/manual database
values. The replacement builds a dict, normalizes `branch`, and returns it.

Branch allow-list validation was also added to student create/update paths.

## `frontend/src/api/studentsApi.js`

### Commit `caa46e6`

#### Removed

```javascript
const query = branch ? `?branch=${encodeURIComponent(branch)}` : "";
```

#### Added

```javascript
const normalizedBranch =
  typeof branch === "string" ? branch.trim().toUpperCase() : "";
const query = normalizedBranch
  ? `?branch=${encodeURIComponent(normalizedBranch)}`
  : "";
```

#### Why

The frontend now trims and uppercases branch values before constructing the
request URL and omits the parameter for empty or whitespace-only values.
URL encoding remains in place for the encoded query parameter. The backend
independently repeats normalization so direct API/Postman requests are also
tolerant.

## `README.md`

### Commit `9e164ee`

#### Removed

- The GET student-list error entry of `-` was replaced.
- The PUT error entry of `400, 404` was replaced.

#### Added

- GET student-list errors document `400 invalid branch`.
- PUT errors document `400, 404, 409`.
- API rules document supported branches:
  `CSE`, `ISE`, `ECE`, `EEE`, `ME`, `CV`.
- API rules document case-insensitive, whitespace-tolerant filtering.
- API rules document that empty/whitespace-only branch query values reset the
  filter.

#### Why

The API reference should match implemented validation and conflict/status
responses.

## `changes.md`

This file was added as part of `caa46e6` and later rewritten to accurately
describe the committed changes and avoid line-number claims that become stale
as code changes.

This rewrite itself is intended to be committed as a follow-up documentation
change.

## Files not changed

`frontend/index.html` was tagged during the audit but was not modified.
