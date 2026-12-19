// All calls to the Flask backend live in this one file.
// Open DevTools -> Network to watch each of these requests.

const BASE_URL = import.meta.env.VITE_API_URL || "http://localhost:5000";

// Send a request and return the "data" part of {"data": ..., "error": ...}.
// Throws an Error with a readable message when something goes wrong.
async function request(path, options = {}) {
  let response;
  try {
    response = await fetch(BASE_URL + path, {
      headers: { "Content-Type": "application/json" },
      ...options,
    });
  } catch {
    // fetch() only throws when no response arrived at all
    // (server not running, wrong URL, or blocked by CORS).
    throw new Error(`Cannot reach the API at ${BASE_URL}. Is the backend running?`);
  }

  // Read the body as text first, so a non-JSON reply does not crash the app.
  const text = await response.text();
  let body;
  try {
    body = JSON.parse(text);
  } catch {
    throw new Error(
      `Request failed: ${response.status} ${response.statusText} (the response was not JSON)`
    );
  }

  if (!response.ok || body.error) {
    throw new Error(body.error || `Request failed with status ${response.status}`);
  }
  return body.data;
}

// GET /api/students  or  GET /api/students?branch=CSE
export function getStudents(branch) {
  const normalizedBranch = typeof branch === "string" ? branch.trim().toUpperCase() : "";
  const query = normalizedBranch ? `?branch=${encodeURIComponent(normalizedBranch)}` : "";
  return request(`/api/students${query}`);
}

// POST /api/students
export function createStudent(student) {
  return request("/api/students", {
    method: "POST",
    body: JSON.stringify(student),
  });
}

// PUT /api/students/<id>
export function updateStudent(id, student) {
  return request(`/api/students/${id}`, {
    method: "PUT",
    body: JSON.stringify(student),
  });
}

// DELETE /api/students/<id>
export function deleteStudent(id) {
  return request(`/api/students/${id}`, { method: "DELETE" });
}
