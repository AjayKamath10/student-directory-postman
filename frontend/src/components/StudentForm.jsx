import { useEffect, useState } from "react";
import { BRANCHES } from "../constants.js";

// Turn on the deliberate classroom bugs with DEMO_BUGS=1 (see DEBUG_EXERCISES.md)
const DEMO_BUGS = import.meta.env.DEMO_BUGS === "1";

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
function StudentForm({ editingStudent, onSave, onCancel }) {
  const [form, setForm] = useState(EMPTY_FORM);
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  // When a different student is picked for editing, fill the form with it.
  useEffect(() => {
    setForm(toFormValues(editingStudent));
    setError("");
  }, [editingStudent]);

  function handleChange(event) {
    const { name, value } = event.target;
    setForm({ ...form, [name]: value });
  }

  async function handleSubmit(event) {
    event.preventDefault(); // stop the browser from reloading the page
    setError("");
    setSaving(true);

    // The JSON body that will be sent to the API
    const student = {
      name: form.name,
      usn: form.usn,
      branch: form.branch || null,
      semester: form.semester === "" ? null : Number(form.semester),
    };
    if (DEMO_BUGS) {
      // DEMO BUG 2: sends "Name" (capital N) instead of "name"
      student.Name = student.name;
      delete student.name;
    }

    try {
      await onSave(student);
      setForm(EMPTY_FORM);
    } catch (err) {
      setError(err.message); // show the API's error message under the form
    } finally {
      setSaving(false);
    }
  }

  return (
    <form className="card student-form" onSubmit={handleSubmit}>
      <h2>{editingStudent ? `Edit student #${editingStudent.id}` : "Add a student"}</h2>

      <label>
        Name
        <input name="name" value={form.name} onChange={handleChange} placeholder="Aarav Sharma" />
      </label>

      <label>
        USN
        <input name="usn" value={form.usn} onChange={handleChange} placeholder="4SF23CS001" />
      </label>

      <label>
        Branch
        <select name="branch" value={form.branch} onChange={handleChange}>
          <option value="">-- choose --</option>
          {BRANCHES.map((b) => (
            <option key={b} value={b}>
              {b}
            </option>
          ))}
        </select>
      </label>

      <label>
        Semester
        <input name="semester" type="number" value={form.semester} onChange={handleChange} placeholder="1-8" />
      </label>

      <div className="form-buttons">
        <button type="submit" disabled={saving}>
          {saving ? "Saving..." : editingStudent ? "Save changes" : "Add student"}
        </button>
        {editingStudent && (
          <button type="button" className="secondary" onClick={onCancel}>
            Cancel
          </button>
        )}
      </div>

      {error && <p className="error">{error}</p>}
    </form>
  );
}

export default StudentForm;
