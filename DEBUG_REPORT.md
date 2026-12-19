# Student Directory debugging report

The original app returned students from the wrong branch and crashed when a USN was reused. With the classroom switch enabled, it also lost semester edits, sent the wrong name field and reported successful deletions for missing students. **All 37 original Postman assertions now pass** with the switch both off and on.

This report compares the local fixes with commit `675392a`. The [classroom exercises](DEBUG_EXERCISES.md) remain available for that revision. The corrected app ignores `DEMO_BUGS` so an old terminal setting cannot bring the three deliberate failures back.

## Test results

| Check | Before | After |
| --- | --- | --- |
| Original Postman collection, normal mode | 33 of 37 passed | 37 of 37 passed |
| Original collection, `DEMO_BUGS=1` | 28 of 37 passed | 37 of 37 passed |
| Updated collection, 15 requests | Added one assertion | 38 of 38 passed on both seeded and empty databases |
| [Python regression suite](backend/test_app.py) | No suite in the original repository | 9 of 9 passed |
| React production build | Passed | Passed |
| Edge at a viewport width of 390 pixels | Page content extended to 576 pixels | Page fits 390 pixels in development and preview |

The collection ran through Newman against Flask over HTTP. The browser checks used Playwright with Microsoft Edge. Each run used a temporary SQLite database. No test used `backend/students.db`. The original collection was run separately to ensure changes to the tests could not hide an existing failure.

## 1. The branch filter returned every student

**Observed in Postman request 03.** On the five sample records, `GET /api/students?branch=CSE` returned five rows. The expected result was Aarav Sharma and Diya Rao. The first unexpected row belonged to ISE. A successful HTTP 200 only confirmed that the request completed.

**Cause.** React put the filter in the URL. In [list_students](backend/app.py), Flask looked for `request.form.get("branch")`, which reads form data from the body. The missing value made the endpoint run its unfiltered query.

**Fix.** Read `request.args.get("branch", "").strip()`, then uppercase a nonempty value for the parameterized SQL query. The same normalization is used when storing a branch.

**Verification.** The regression test checks row counts and branch values. Both `CSE` and ` cSe ` return two rows, a blank filter returns all five, and `EEE` returns an empty list. Checking the count also catches a filter that always returns an empty list.

## 2. Duplicate USNs produced HTTP 500 and an HTML page

**Observed in request 10 and a separate PUT test.** A duplicate create caused three failed Postman assertions. The status was 500 instead of 409, and both JSON checks failed while parsing the opening `<` of Flask's HTML error page. Editing a student to use someone else's USN produced the same database error.

**Cause.** SQLite enforces the unique constraint on `students.usn`. Neither write path handled the resulting `sqlite3.IntegrityError`. A duplicate could also arise after trimming spaces and converting a USN to uppercase.

**Fix.** The [Flask error handler](backend/app.py) rolls back a failed write, identifies the USN constraint and returns HTTP 409 with the response below. The database remains responsible for uniqueness, including when two writes arrive close together. Other integrity errors still follow the server error path, which now returns a generic JSON message.

```json
{"data": null, "error": "USN already exists"}
```

**Verification.** Creating a duplicate leaves the row count unchanged. A PUT that changes both the name and USN to conflicting data leaves the entire original record intact. The same student can still save changes while keeping its own USN. Edge also displayed the conflict message under the form.

## 3. Semester changes disappeared and invalid values passed validation

**Observed in requests 11 and 12 with the classroom switch enabled.** Sending `{"branch":"ISE","semester":5}` changed the branch but left semester 3 in the response. A second update with semester 0 incorrectly returned 200.

**Cause.** [update_student](backend/app.py) merges supplied fields into the saved student to support partial updates. The classroom branch removed `semester` from the fields copied during that merge. Validation then examined the old, valid semester.

**Fix.** The merge always considers `name`, `usn`, `branch` and `semester`. Omitted fields keep their saved values. Explicit `null` clears an optional field. A supplied semester must be an integer from 1 through 8 or null.

**Verification.** After setting semester 5 and then clearing it, a separate GET confirmed each saved state. The tests reject 0, 9, `true`, `"3"` and 3.5 with HTTP 400 and confirm that the previous semester survives. The form also lets Flask explain a fractional value using the same validation message.

## 4. A filled-in name was reported as missing

**Observed in Edge with the classroom switch enabled.** The API accepted Postman request 04, but the browser got HTTP 400 and `name is required`. The browser sent the first payload below. The corrected form sends the second.

```json
{"usn":"abc123","branch":"CSE","semester":3,"Name":"Test Student"}
```

```json
{"name":"Test Student","usn":"abc123","branch":"CSE","semester":3}
```

**Cause and fix.** JSON keys are case-sensitive. [StudentForm.jsx](frontend/src/components/StudentForm.jsx) built the correct object, then replaced `name` with `Name`. A POST lost the required field and a partial PUT could quietly retain the old name. Removing that rewrite keeps both operations consistent. Vite no longer exposes the classroom environment prefix.

**Verification.** The browser received HTTP 201, displayed the new row and successfully changed its name and semester through PUT.

## 5. Deleting a missing student reported success

**Observed in request 15 with the classroom switch enabled.** A DELETE for a nonexistent ID returned HTTP 200 and a success object even though SQLite removed zero rows.

**Cause and fix.** The classroom switch bypassed the row-count check in [delete_student](backend/app.py). The endpoint now checks `cursor.rowcount` on every delete. Deleting an existing student returns 200. Repeating that request returns 404 with the following body.

```json
{"data": null, "error": "Student not found"}
```

**Verification.** A regression test deletes the same ID twice. In Edge, a separate API client deleted a student while the page still showed its row. Clicking Delete on that row displayed the error and refreshed the remaining four students. The original UI used a single error state for both loading and deleting, so a failed delete could hide the entire table.

## 6. Invalid data and empty directories

| Problem | Cause and fix | Verification |
| --- | --- | --- |
| A boolean name or numeric USN could be saved as text | [app.py](backend/app.py) called `str()` before validation. It now checks input types first. Names and USNs must be nonblank strings. A branch may be a string or null. | POST and PUT both return 400 for a boolean name, numeric USN or array branch. |
| A very large student ID caused HTTP 500 | Flask could parse `9223372036854775808`, but SQLite could not bind that value to a signed 64-bit integer. A request check now rejects IDs above the SQLite limit before querying. | GET, PUT and DELETE all returned JSON with status 404 for this ID. |
| The five samples reappeared after deleting all students and restarting | [init_db](backend/db.py) treated every empty table as a new installation. It now seeds only when creating the table. | The test deletes every row, calls initialization again and confirms that the list remains empty. |

The last change is a deliberate persistence choice. To start again with samples, stop the server and rename the database file as a backup before restarting. No schema migration is required.

## 7. Browser timing, form state and layout

### Editing could clear an unchanged branch

During a fast edit after a duplicate-USN error, the browser sent `"branch":null` for a CSE student even though the intended changes were the name and semester. The old form copied student values in an effect after rendering. That left a window where the selected student's ID and the form values could disagree.

[App.jsx](frontend/src/App.jsx) now keys the form by student ID. The form initializes directly from that student on its first render. A saved branch outside the standard list also gets an option so the user can see it. The repeat test kept CSE in the PUT payload, and a separate record with branch PHY showed PHY in the editor.

### Slow requests could overwrite newer work

The old list loader applied every response as soon as it arrived. A slow CSE response could overwrite a newer ISE selection. A save could also finish after another student had been selected, resetting the new edit.

The list effect now ignores responses from previous filters and refreshes. After a write, the current filter determines the next query. The form and [table actions](frontend/src/components/StudentTable.jsx) share a pending state while a write is in flight.

The browser test delayed CSE until ISE had loaded, then released CSE. The table still showed only the ISE student. During a delayed POST, the name field and Edit and Delete buttons were disabled. The new record appeared when the request completed.

### Small screens and production preview

The table's minimum width forced the page wider than the screen. [App.css](frontend/src/App.css) now allows the list to shrink and scroll horizontally inside its card. The filter header can wrap. At 390 pixels wide, the page now fits the viewport while all table columns remain accessible.

Flask permits browser requests from `http://localhost:5173`. Vite preview previously used a different default port. [vite.config.js](frontend/vite.config.js) now uses 5173 for both development and preview, preserving the existing CORS rule. Run one frontend server at a time. The browser checks passed against both servers.

## 8. Postman could target an existing student

The original collection assumed that student 1 was safe to edit or delete, ID 99999 was missing and sample USN `4SF23CS001` still existed. Running requests individually or after changing the sample records could modify the wrong student or produce misleading results.

The [updated collection](postman/StudentDirectory.postman_collection.json) uses the following sequence.

1. Request 04 resets the target to ID 0, generates a USN using the full timestamp, and saves the ID returned by the successful create. The API generates positive IDs.
2. Request 10 reuses that USN to test a true conflict on both populated and empty directories.
3. Request 14 checks that the returned deleted ID matches the test student, then resets the variables. This is the additional assertion.
4. Requests 06, 13 and 15 use ID 0 for the missing-record cases.

Import the updated file again if Postman still has an older copy. Run the collection in order against a local test database. Requests 04, 11 and 14 intentionally create, change and delete a test record.

## Repeat the checks

From the repository root in PowerShell, use the local virtual environment and installed frontend dependencies. For a fresh clone, follow the [setup instructions](README.md) first and substitute your virtual environment's folder name if needed.

```powershell
.\backend\.venv\Scripts\python.exe -m unittest discover -s backend -v
npm.cmd --prefix frontend run build
```

The Python suite creates its own temporary databases. To run the Postman and browser checks manually, start the backend and frontend in separate terminals from the repository root.

```powershell
# Terminal 1
.\backend\.venv\Scripts\python.exe backend\app.py
```

```powershell
# Terminal 2
npm.cmd --prefix frontend run dev
```

- In Postman, import the collection, confirm `baseUrl` is `http://localhost:5000` and run requests 01 through 15. Expect 38 passing assertions. The intended 400, 404 and 409 responses count as successes when their status and body match.
- In Edge, open `http://localhost:5173` and the Network panel. Add a new CSE student, try the same USN again, edit the original student's name and semester, filter by CSE, then delete the test student. Confirm the status codes are 201, 409, 200, 200 and 200 respectively.
- For preview, stop the dev server and run `npm.cmd --prefix frontend run preview` after building. Repeat the same browser steps.

**Test scope.** These checks ran on Windows with Python 3.13.14, Node.js 24.14.0, Newman 6.2.3 and Edge. Newman emitted a Node deprecation warning for `fs.F_OK` in its own tooling. It completed every collection run. The Python tests and updated collection are part of the repository. The automated Edge checks were run separately, and the steps above provide a manual way to repeat the main flows. Other browser engines and production hosting configurations were outside this test run.
