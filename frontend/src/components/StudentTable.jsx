// Shows the list of students, or a loading / empty / error message.
function StudentTable({ students, loading, error, disabled, onEdit, onDelete }) {
  if (loading) return <p className="status">Loading students...</p>;
  if (error) return <p className="error">{error}</p>;
  if (students.length === 0) return <p className="status">No students found.</p>;

  return (
    <table>
      <thead>
        <tr>
          <th>ID</th>
          <th>Name</th>
          <th>USN</th>
          <th>Branch</th>
          <th>Semester</th>
          <th>Actions</th>
        </tr>
      </thead>
      <tbody>
        {students.map((s) => (
          <tr key={s.id}>
            <td>{s.id}</td>
            <td>{s.name}</td>
            <td>{s.usn}</td>
            <td>{s.branch ?? "-"}</td>
            <td>{s.semester ?? "-"}</td>
            <td className="actions">
              <button className="secondary" disabled={disabled} onClick={() => onEdit(s)}>
                Edit
              </button>
              <button className="danger" disabled={disabled} onClick={() => onDelete(s)}>
                Delete
              </button>
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

export default StudentTable;
