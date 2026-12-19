# Debugging exercises for the original classroom version

> These exercises describe commit `675392a`. The corrected app ignores `DEMO_BUGS`.
> See the [debugging report](DEBUG_REPORT.md) for the working version.
> To practice on the original code without overwriting the fixes, run
> `git worktree add --detach ../student-directory 675392a` from the repository root.
> Follow the instructions below only in that separate copy with disposable sample data.

Three deliberate bugs are built into the app. They are **off by default** and switch on
with the environment variable `DEMO_BUGS=1`.

| # | Where | Turned on by |
|---|-------|--------------|
| 1 | Backend: PUT ignores `semester` | `DEMO_BUGS=1` when starting the **backend** |
| 2 | Frontend: form sends `"Name"` instead of `"name"` | `DEMO_BUGS=1` when starting the **frontend** |
| 3 | Backend: DELETE of a missing id returns 200 | `DEMO_BUGS=1` when starting the **backend** |

The backend and frontend read the variable separately, so you can turn on just one side.

## Switching the bugs on

Stop the server(s) with **Ctrl+C**, then start them like this.

**Windows (PowerShell)**

```powershell
# backend (terminal 1, inside student-directory\backend with the venv active)
$env:DEMO_BUGS = "1"; python app.py

# frontend (terminal 2, inside student-directory\frontend)
$env:DEMO_BUGS = "1"; npm run dev
```

Command Prompt (cmd): `set DEMO_BUGS=1` and then `python app.py` / `npm run dev`.

**macOS / Linux**

```bash
DEMO_BUGS=1 python app.py      # backend
DEMO_BUGS=1 npm run dev        # frontend
```

The backend prints `DEMO_BUGS is ON - deliberate bugs are active!` when it starts.

**To switch them off again:** close the terminal, or run `Remove-Item Env:DEMO_BUGS` (PowerShell) /
`set DEMO_BUGS=` (cmd) / `unset DEMO_BUGS` (macOS/Linux), then restart.

## The debugging question to ask every time

> **Is the bug in the frontend or in the backend?**
>
> - **Postman** talks to the backend directly. If Postman shows the problem, the **backend** is wrong.
> - If Postman works but the app does not, compare the browser's request (DevTools > Network)
>   with the Postman request. The difference points to the **frontend**.

DevTools: press **F12** (or **Cmd+Option+I** on Mac), open the **Network** tab, and click a request
to see its **Headers**, **Payload** (what the browser sent) and **Response** (what the server answered).

---

## Bug 1: PUT ignores the semester field (backend)

**Symptom**
Edit a student, change the semester from 3 to 5, and click **Save changes**. There is no error,
but the table still shows semester 3. Changes to name, USN or branch do save.

**Find it with browser DevTools**
1. Open the Network tab and save the edit again.
2. Click the `PUT /api/students/<id>` request.
3. **Payload** shows `"semester": 5`, so the browser sent the right value.
4. **Response** shows `"semester": 3` with status 200, so the server got 5 but did not save it.
   The frontend is fine; look at the backend.

**Find it with Postman**
1. Run **04 Create student (valid)** (it sets `{{studentId}}`), then **11 Update student**.
2. The test *"branch and semester were updated"* fails: `expected 3 to deeply equal 5`.
3. The branch did change to ISE, so only `semester` is ignored.
   This proves the bug is in the backend, because no browser was involved.

**Fix**
In `backend/app.py`, function `update_student`, the list of fields copied from the request
leaves out `semester` when `DEMO_BUGS` is on. Delete the `if DEMO_BUGS:` block so the list is always:

```python
fields = ["name", "usn", "branch", "semester"]
```

Restart the backend and run request 11 again. It should pass.

---

## Bug 2: The form sends "Name" instead of "name" (frontend)

**Symptom**
Fill in the **Add a student** form and click **Add student**. The red message
**"name is required"** appears under the form, even though you typed a name.
(When editing, the name change is silently ignored while other changes save.)

**Find it with browser DevTools**
1. Open the Network tab and submit the form again.
2. Click the `POST /api/students` request (status **400**, shown in red).
3. **Payload** shows `{"usn": "...", "branch": ..., "semester": ..., "Name": "Neha"}`.
   The key is `Name` with a capital **N**.
4. **Response** shows `{"data": null, "error": "name is required"}`. The backend is right:
   JSON keys are case-sensitive and it never got a `name` key.

**Find it with Postman**
1. Run **04 Create student (valid)**. It passes with **201**, so the backend accepts a correct body.
2. Copy the browser's payload from DevTools into a Postman POST body and send it. You get the same 400.
   Change `Name` to `name` and it works.
3. Conclusion: the backend is fine; the frontend builds the wrong JSON.

**Fix**
In `frontend/src/components/StudentForm.jsx`, function `handleSubmit`, remove the
`if (DEMO_BUGS) { ... }` block that renames `name` to `Name`. The body must use the key `name`:

```js
const student = {
  name: form.name,
  usn: form.usn,
  branch: form.branch || null,
  semester: form.semester === "" ? null : Number(form.semester),
};
```

Vite reloads the page by itself after you save the file.

---

## Bug 3: DELETE of a missing id returns 200 instead of 404 (backend)

**Symptom**
Deleting a student that does not exist reports success. Clients cannot tell
"deleted" apart from "there was nothing to delete".
The app looks fine with normal use, which is why status codes need testing.

**Find it with browser DevTools**
1. Open the app in **two tabs**. Delete the same student in tab 1, then in tab 2.
2. In tab 2 the Network tab shows `DELETE /api/students/<id>` with status **200**
   and response `{"data": {"deleted": <id>}, "error": null}`, even though the student was already gone.
3. Or type this in the DevTools **Console** on the app page:
   ```js
   fetch("http://localhost:5000/api/students/99999", { method: "DELETE" }).then(r => r.status)
   ```
   It prints `200`, but it should print `404`.
4. The Flask terminal also shows `DELETE /api/students/99999 -> 200`.

**Find it with Postman**
1. Run **15 Delete student - not found**.
2. The test *"Status code is 404"* fails: `expected response to have status code 404 but got 200`.
3. The test *"data is null and error has a message"* also fails, because `error` is `null`.

**Fix**
In `backend/app.py`, function `delete_student`, the "nothing was deleted" check is skipped
when `DEMO_BUGS` is on. Make it depend only on the row count:

```python
if cursor.rowcount == 0:
    return fail("Student not found", 404)
```

Restart the backend and run request 15 again. It should pass.
