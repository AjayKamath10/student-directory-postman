import { useState } from "react";
import { BRANCHES } from "../constants.js";

const EMPTY_FORM = { name: "", usn: "", branch: "", semester: "" };

// Turn a student from the API into form values (inputs need strings, not null).
function toFormValues(student) {
  if (!student) return EMPTY_FORM;
  return {
    name: student.name ?? "",
    usn: student.usn ?? "",
    branch: student.branch ?? "",
    semester: student.semester == null ? "" : String(student.semester),
  };
}

// Add / edit form. There is no browser-side validation on purpose,
// so you can see the API's own error messages under the form.
function StudentForm({ editingStudent, pending, onSave, onCancel }) {
  // App keys this form by student ID so the first render has the correct values.
  const [form, setForm] = useState(() => toFormValues(editingStudent));
  const [error, setError] = useState("");
  const disabled = Boolean(pending);

  function handleChange(event) {
    const { name, value } = event.target;
    setForm((previous) => ({ ...previous, [name]: value }));
  }

  async function handleSubmit(event) {
    event.preventDefault(); // stop the browser from reloading the page
    setError("");

    // The JSON body that will be sent to the API
    const student = {
      name: form.name,
      usn: form.usn,
      branch: form.branch || null,
      semester: form.semester === "" ? null : Number(form.semester),
    };

    try {
      await onSave(student);
      setForm(EMPTY_FORM);
    } catch (err) {
      setError(err.message); // show the API's error message under the form
    }
  }

  return (
    <form className="card student-form" onSubmit={handleSubmit}>
      <h2>{editingStudent ? `Edit student #${editingStudent.id}` : "Add a student"}</h2>

      <label>
        Name
        <input disabled={disabled} name="name" value={form.name} onChange={handleChange} placeholder="Aarav Sharma" />
      </label>

      <label>
        USN
        <input disabled={disabled} name="usn" value={form.usn} onChange={handleChange} placeholder="4SF23CS001" />
      </label>

      <label>
        Branch
        <select disabled={disabled} name="branch" value={form.branch} onChange={handleChange}>
          <option value="">-- choose --</option>
          {form.branch && !BRANCHES.includes(form.branch) && (
            <option value={form.branch}>{form.branch}</option>
          )}
          {BRANCHES.map((b) => (
            <option key={b} value={b}>
              {b}
            </option>
          ))}
        </select>
      </label>

      <label>
        Semester
        <input disabled={disabled} name="semester" type="number" step="any" value={form.semester} onChange={handleChange} placeholder="1-8" />
      </label>

      <div className="form-buttons">
        <button type="submit" disabled={disabled}>
          {pending === "save" ? "Saving..." : editingStudent ? "Save changes" : "Add student"}
        </button>
        {editingStudent && (
          <button type="button" className="secondary" disabled={disabled} onClick={onCancel}>
            Cancel
          </button>
        )}
      </div>

      {error && <p className="error">{error}</p>}
    </form>
  );
}

export default StudentForm;
