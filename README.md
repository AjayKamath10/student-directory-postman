# Student Directory

A tiny full-stack app for learning **how a frontend talks to a backend** and
**how to debug an API with Postman**.

- **backend/**: Python Flask REST API + SQLite (built-in `sqlite3` module)
- **frontend/**: React app (Vite), plain CSS, `fetch` for API calls
- **postman/**: a ready-made Postman collection with tests
- [Debugging report](DEBUG_REPORT.md) with fixes, examples and test results
- [Original exercises](DEBUG_EXERCISES.md) for the classroom version

---

## How the pieces talk to each other

```
 +-----------+   1. you click "Add student"
 |  Browser  |
 +-----+-----+
       |
       v
 +--------------------------+   2. React runs fetch("http://localhost:5000/api/students",
 |  React app (Vite)        |      { method: "POST", body: JSON })
 |  http://localhost:5173   |      -> code in src/api/studentsApi.js
 +-----------+--------------+
             |  HTTP request (JSON)              ^  HTTP response (JSON)
             v                                   |  {"data": ..., "error": null}
 +--------------------------+                    |
 |  Flask API               |  3. Flask checks the data, runs SQL,
 |  http://localhost:5000   |     and sends back JSON + a status code
 +-----------+--------------+     (200, 201, 400, 404, 409 ...)
             |  SQL (sqlite3)                    ^  rows
             v                                   |
 +--------------------------+                    |
 |  SQLite file             |  4. data is stored in backend/students.db
 |  backend/students.db     |
 +--------------------------+

 Postman skips the browser and React: it sends HTTP requests straight to Flask.
```

---

## Prerequisites

| Tool | Version | Check with |
|------|---------|------------|
| Python | 3.10 or newer | `python --version` (Windows) / `python3 --version` (macOS/Linux) |
| Node.js | 20.19+ or 22.12+ | `node --version` |
| Postman | Desktop app (recommended) | https://www.postman.com/downloads/ |

> The Postman **web** version can only reach `localhost` if you also install the Postman Agent.
> The desktop app works out of the box.

---

## 1. Run the backend (terminal 1)

Start both terminals in the parent folder of the cloned repository.

### Windows (PowerShell)

```powershell
cd student-directory-postman\backend
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py
```

> If PowerShell says *"running scripts is disabled"*, run this once and then activate again:
> `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`
> (Or skip activation and use `.\venv\Scripts\python.exe app.py` directly.)
>
> Using Command Prompt (cmd) instead? Activate with `venv\Scripts\activate.bat`.

### macOS / Linux

```bash
cd student-directory-postman/backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python app.py
```

You should see:

```
Seeded 5 sample students.
Student Directory API running on http://localhost:5000
```

Check it: open http://localhost:5000/api/health in the browser. You should see `{"data":"ok","error":null}`.

Every request is printed in this terminal, e.g. `GET /api/students -> 200`.
After you change backend code, stop the server with **Ctrl+C** and run `python app.py` again.

Next time you only need to activate the venv and run `python app.py`.

---

## 2. Run the frontend (terminal 2)

### Windows (PowerShell)

```powershell
cd student-directory-postman\frontend
npm ci
npm run dev
```

### macOS / Linux

```bash
cd student-directory-postman/frontend
npm ci
npm run dev
```

Then open **http://localhost:5173** in your browser.

The frontend calls `http://localhost:5000` by default. To use a different backend address,
copy `.env.example` to `.env` and change `VITE_API_URL`, then restart `npm run dev`.

---

## 3. Use the Postman collection

1. Open Postman and click **Import** (top left).
2. Choose the file `student-directory-postman/postman/StudentDirectory.postman_collection.json`.
3. The collection **Student Directory** appears in the left sidebar with 15 requests.
4. Make sure the backend is running, open a request and click **Send**.
5. Look at the **Test Results** tab under the response to see which checks passed.
6. To run everything at once: click the `...` next to the collection, choose **Run collection**,
   then **Run Student Directory**. Requests run in order 01 to 15.

Run request 04 before 05, 10, 11, 12 or 14. Request 14 deletes the test record and resets the variables.

Collection variables (click the collection, then the **Variables** tab):

| Variable | Meaning |
|----------|---------|
| `baseUrl` | Where the backend runs. Default `http://localhost:5000` |
| `studentId` | Filled in automatically by "04 Create student (valid)" |
| `newUsn` | A fresh USN made by the pre-request script of request 04 |

---

## API reference

Every response is JSON with the same shape:

```json
{ "data": <the result>, "error": null }          // success
{ "data": null, "error": "what went wrong" }     // failure
```

| Method | URL | Body | Success | Errors |
|--------|-----|------|---------|--------|
| GET | `/api/health` | - | 200 `"ok"` | - |
| GET | `/api/students` (optional `?branch=CSE`) | - | 200 list | - |
| GET | `/api/students/<id>` | - | 200 student | 404 |
| POST | `/api/students` | `{"name", "usn", "branch", "semester"}` | 201 new student | 400, 409 |
| PUT | `/api/students/<id>` | any of the fields above | 200 updated student | 400, 404, 409 |
| DELETE | `/api/students/<id>` | - | 200 | 404 |

`name` and `usn` must be nonblank strings. USNs are trimmed, uppercased and unique.
`branch` accepts a string or null. `semester` accepts an integer from 1 to 8 or null.
Omitting a field on PUT keeps its saved value. Sending null clears an optional field.

Example body for POST:

```json
{ "name": "Priya Shetty", "usn": "4SF23CS010", "branch": "CSE", "semester": 3 }
```

---

## Project structure

```
student-directory-postman/
├── backend/
│   ├── app.py              # Flask app: routes, validation, logging, CORS
│   ├── test_app.py         # API regression tests using temporary databases
│   ├── db.py               # SQLite connection, table creation, sample data
│   ├── requirements.txt
│   └── students.db         # created on first run (not in git)
├── frontend/
│   ├── index.html
│   ├── vite.config.js
│   ├── .env.example
│   └── src/
│       ├── main.jsx
│       ├── App.jsx                     # page layout, loads students, handles delete
│       ├── App.css
│       ├── constants.js                # list of branches
│       ├── api/studentsApi.js          # ALL fetch calls to the backend
│       └── components/
│           ├── StudentForm.jsx         # add / edit form, shows API errors
│           └── StudentTable.jsx        # table + loading / empty / error states
├── postman/
│   └── StudentDirectory.postman_collection.json
├── DEBUG_REPORT.md
├── DEBUG_EXERCISES.md
└── README.md
```

---

## Verify the fixes

With the backend environment active, run `python -m unittest -v` in `backend/`.
Run `npm run build` in `frontend/`. Stop the dev server before running `npm run preview`
because both use the allowed browser origin `http://localhost:5173`.

The fixed version ignores `DEMO_BUGS`. See the [debugging report](DEBUG_REPORT.md)
for before and after results and the [original exercises](DEBUG_EXERCISES.md) for practice.

---

## Troubleshooting

| Problem | Likely cause / fix |
|---------|--------------------|
| Page says *"Cannot reach the API at http://localhost:5000"* | The backend is not running, or runs on another port. Start it in terminal 1. |
| DevTools console shows a **CORS** error | Open the app at exactly `http://localhost:5173` (not `127.0.0.1:5173`). The backend only allows that origin. |
| `npm run dev` says port 5173 is in use | Another app is using it. Stop it; the port is fixed because of the CORS rule. |
| Port 5000 already in use (often on macOS) | On macOS, turn off **System Settings > General > AirDrop & Handoff > AirPlay Receiver**. Or run the backend on another port (`PORT=5001 python app.py`, or `$env:PORT="5001"; python app.py` in PowerShell) and set `VITE_API_URL=http://localhost:5001` in `frontend/.env` and `baseUrl` in Postman. |
| `pip install` fails with an SSL certificate error (college/company network) | Try `pip install --use-feature=truststore -r requirements.txt`. |
| Want the 5 sample students back | Stop the backend, back up and rename `backend/students.db`, start it again. |
