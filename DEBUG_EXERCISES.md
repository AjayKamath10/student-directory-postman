# Debugging notes

The reported issues have been fixed:

- The branch filter reads the `branch` query parameter.
- Duplicate USNs return `409 Conflict` with `{"data": null, "error": "USN already exists"}`.
- Student updates save the semester, form submissions send the lowercase `name` field, and deleting a missing student returns `404`.

The `DEMO_BUGS` switches have been removed, so these bugs can no longer be enabled.

## Postman request setup

Set `baseUrl` to `http://localhost:5001` for the currently running instance because another local project is using port 5000. If port 5000 is free when you start the backend, use `http://localhost:5000` instead.

To list or filter students, use **GET**, not POST:

```text
GET {{baseUrl}}/api/students
GET {{baseUrl}}/api/students?branch=CSE
```

In Postman, the branch filter can also be entered under **Params** with key `branch` and value `CSE`. A POST request without a JSON body is invalid and returns `400 Request body must be a JSON object`.

To create a student, use **POST** `{{baseUrl}}/api/students`, select **Body > raw > JSON**, and send:

```json
{
  "name": "Priya Shetty",
  "usn": "4SF23CS010",
  "branch": "CSE",
  "semester": 3
}
```

Sending the same USN again returns `409 Conflict`; use a new USN for each successful create.

## API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/health` | Check that the backend is running |
| GET | `/api/students` | List all students |
| GET | `/api/students?branch=CSE` | Filter students by branch |
| GET | `/api/students/{id}` | Get one student |
| POST | `/api/students` | Create a student |
| PUT | `/api/students/{id}` | Update a student |
| DELETE | `/api/students/{id}` | Delete a student |
