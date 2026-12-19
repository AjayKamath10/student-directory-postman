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
  const [deleteError, setDeleteError] = useState("");
  const [revision, setRevision] = useState(0);
  const [pending, setPending] = useState(null);
  const [editingStudent, setEditingStudent] = useState(null); // null = adding a new one

  // Ignore older responses if the filter changes or a write triggers a refresh.
  useEffect(() => {
    let current = true;
    setLoading(true);
    setError("");
    getStudents(branch)
      .then((data) => {
        if (current) setStudents(data);
      })
      .catch((err) => {
        if (current) setError(err.message);
      })
      .finally(() => {
        if (current) setLoading(false);
      });
    return () => {
      current = false;
    };
  }, [branch, revision]);

  // Called by the form. If this throws, the form shows the error message.
  async function handleSave(student) {
    setPending("save");
    try {
      if (editingStudent) {
        await updateStudent(editingStudent.id, student);
        setEditingStudent(null);
      } else {
        await createStudent(student);
      }
      setDeleteError("");
      setRevision((value) => value + 1);
    } finally {
      setPending(null);
    }
  }

  async function handleDelete(student) {
    if (!window.confirm(`Delete ${student.name} (${student.usn})?`)) return;
    setPending("delete");
    try {
      await deleteStudent(student.id);
      setEditingStudent((editing) => (editing?.id === student.id ? null : editing));
      setDeleteError("");
    } catch (err) {
      setDeleteError(err.message);
    } finally {
      setPending(null);
      setRevision((value) => value + 1);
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
              <select value={branch} onChange={(e) => {
                setBranch(e.target.value);
                setDeleteError("");
              }}>
                <option value="">All</option>
                {BRANCHES.map((b) => (
                  <option key={b} value={b}>
                    {b}
                  </option>
                ))}
              </select>
            </label>
          </div>

          {deleteError && <p className="error" role="alert">{deleteError}</p>}
          <StudentTable
            students={students}
            disabled={pending !== null}
            loading={loading}
            error={error}
            onEdit={setEditingStudent}
            onDelete={handleDelete}
          />
        </section>

        <StudentForm
          key={editingStudent?.id ?? "new"}
          pending={pending}
          editingStudent={editingStudent}
          onSave={handleSave}
          onCancel={() => setEditingStudent(null)}
        />
      </main>
    </div>
  );
}

export default App;
