import { useEffect, useState } from "react";
import { createStudent, deleteStudent, getStudents, updateStudent } from "./api/studentsApi.js";
import StudentForm from "./components/StudentForm.jsx";
import StudentTable from "./components/StudentTable.jsx";
import { BRANCHES } from "./constants.js";

function App() {
  const [students, setStudents] = useState([]);
  const [branch, setBranch] = useState(""); // "" means all branches
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [editingStudent, setEditingStudent] = useState(null); // null = adding a new one

  // Ask the API for the students (filtered by branch if one is chosen).
  async function loadStudents() {
    setLoading(true);
    setError("");
    try {
      const data = await getStudents(branch);
      setStudents(data);
    } catch (err) {
      setError(err.message);
      setStudents([]);
    } finally {
      setLoading(false);
    }
  }

  // Load when the page opens and every time the branch filter changes.
  useEffect(() => {
    loadStudents();
  }, [branch]);

  // Called by the form. If this throws, the form shows the error message.
  async function handleSave(student) {
    const normalizedUsn = student.usn.trim().toUpperCase();
    const allStudents = await getStudents();
    const duplicate = allStudents.some(
      (existing) =>
        existing.id !== (editingStudent && editingStudent.id) &&
        existing.usn.trim().toUpperCase() === normalizedUsn
    );
    if (duplicate) {
      throw new Error("USN already exists");
    }

    student.usn = normalizedUsn;
    if (editingStudent) {
      await updateStudent(editingStudent.id, student);
      setEditingStudent(null);
    } else {
      await createStudent(student);
    }
    loadStudents();
  }

  async function handleDelete(student) {
    if (!window.confirm(`Delete ${student.name} (${student.usn})?`)) return;
    try {
      await deleteStudent(student.id);
      if (editingStudent && editingStudent.id === student.id) setEditingStudent(null);
      loadStudents();
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div className="page">
      <header>
        <h1>Student Directory</h1>
        <p className="subtitle">React frontend talking to a Flask + SQLite API</p>
      </header>

      <main className="layout">
        <section className="card list">
          <div className="list-header">
            <h2>Students</h2>
            <label className="filter">
              Branch:
              <select value={branch} onChange={(e) => setBranch(e.target.value)}>
                <option value="">All</option>
                {BRANCHES.map((b) => (
                  <option key={b} value={b}>
                    {b}
                  </option>
                ))}
              </select>
            </label>
          </div>

          <StudentTable
            students={students}
            loading={loading}
            error={error}
            onEdit={setEditingStudent}
            onDelete={handleDelete}
          />
        </section>

        <StudentForm
          editingStudent={editingStudent}
          onSave={handleSave}
          onCancel={() => setEditingStudent(null)}
        />
      </main>
    </div>
  );
}

export default App;
