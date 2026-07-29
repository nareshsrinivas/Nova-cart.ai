import { useEffect, useState } from "react";
import { listDocuments, uploadDocument } from "../services/api";

export default function Documents() {
  const [docs, setDocs] = useState([]);
  const [error, setError] = useState("");

  async function refresh() {
    try {
      setDocs(await listDocuments());
    } catch (err) {
      setError(err.message);
    }
  }

  useEffect(() => {
    refresh();
  }, []);

  async function handleUpload(e) {
    const file = e.target.files[0];
    if (!file) return;
    try {
      await uploadDocument(file);
      await refresh();
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div style={{ maxWidth: 700, margin: "40px auto", fontFamily: "sans-serif" }}>
      <h2>Documents</h2>
      <input type="file" onChange={handleUpload} />
      {error && <p style={{ color: "red" }}>{error}</p>}
      <table style={{ width: "100%", marginTop: 16, borderCollapse: "collapse" }}>
        <thead>
          <tr>
            <th align="left">Filename</th>
            <th align="left">Department</th>
            <th align="left">Status</th>
          </tr>
        </thead>
        <tbody>
          {docs.map((d) => (
            <tr key={d.id}>
              <td>{d.filename}</td>
              <td>{d.department || "-"}</td>
              <td>{d.processing_status}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
