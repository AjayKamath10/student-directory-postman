# Bug Fixes

This app had three opt-in demonstration bugs and one API filtering bug. All four are fixed.

| Error | Cause | Fix |
|---|---|---|
| `PUT /api/students/<id>` ignored `semester` when demo mode was enabled | The demo-mode branch omitted `semester` from the fields copied from the request. | Removed the demo-mode branch; updates always include `name`, `usn`, `branch`, and `semester`. |
| The student form could send `"Name"` instead of `"name"` in demo mode | The demo-mode branch changed the JSON key, but the API expects the case-sensitive `name` key. | Removed the key-renaming branch; the form always sends `name`. |
| Deleting a missing student could return 200 in demo mode | The demo-mode condition skipped the zero-row check. | Always return 404 when the delete affects no rows. |
| `GET /api/students?branch=ISE` returned every student | The route read form data instead of the URL query string. | Read the filter with Flask's `request.args`. |

The three demonstration bugs are no longer switchable with `DEMO_BUGS`. The branch filter
matches the documented `?branch=...` API parameter.

## Verification

- `npm run build` completes successfully.
- Backend Python modules compile successfully.
- API checks confirm the branch filter returns only matching students, semester updates
  persist, and deleting a missing student returns 404.
