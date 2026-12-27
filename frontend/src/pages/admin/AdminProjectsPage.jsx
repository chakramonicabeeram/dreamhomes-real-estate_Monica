import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { apiRequest } from "../../api/client";
import "../../styles/admin_style.css";

const EMPTY_FORM = {
  project_code: "",
  project_name: "",
  project_type: "Township",
  location: "",
  city: "",
  total_area: "",
  area_unit: "Acres",
  description: "",
};

export default function AdminProjectsPage() {
  const [projects, setProjects] = useState([]);
  const [form, setForm] = useState(EMPTY_FORM);
  const [q, setQ] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  async function loadProjects(nextQ = q, nextStatus = statusFilter) {
    const params = new URLSearchParams();
    if (nextQ.trim()) params.set("q", nextQ.trim());
    if (nextStatus) params.set("status", nextStatus);
    const data = await apiRequest(`/api/admin/projects?${params.toString()}`);
    setProjects(data.projects || []);
  }

  useEffect(() => {
    loadProjects().catch((err) => setError(err.message));
  }, []);

  async function handleCreate(e) {
    e.preventDefault();
    setMessage("");
    setError("");
    try {
      const res = await apiRequest("/api/admin/projects", {
        method: "POST",
        body: JSON.stringify(form),
      });
      setMessage(res.message);
      setForm(EMPTY_FORM);
      await loadProjects();
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div className="admin-container">
      <div className="page-heading">
        <div>
          <span className="eyebrow">Development Portfolio</span>
          <h1 className="admin-title">Projects</h1>
        </div>
        <Link className="btn btn-outline" to="/admin/dashboard">
          Back to Dashboard
        </Link>
      </div>

      {message && <div className="alert alert-success">{message}</div>}
      {error && <div className="alert alert-danger">{error}</div>}

      <div className="grid-2">
        <div className="panel">
          <h2 className="section-title" style={{ marginBottom: 12 }}>
            Create Project
          </h2>
          <form onSubmit={handleCreate} style={{ display: "grid", gap: 12 }}>
            <input
              className="form-control"
              type="text"
              required
              placeholder="Project Code (e.g., DH-PH2) *"
              value={form.project_code}
              onChange={(e) => setForm({ ...form, project_code: e.target.value })}
            />
            <input
              className="form-control"
              type="text"
              required
              placeholder="Project Name *"
              value={form.project_name}
              onChange={(e) => setForm({ ...form, project_name: e.target.value })}
            />
            <input
              className="form-control"
              type="text"
              required
              placeholder="Project Type *"
              value={form.project_type}
              onChange={(e) => setForm({ ...form, project_type: e.target.value })}
            />
            <div className="grid-2">
              <input
                className="form-control"
                type="text"
                required
                placeholder="Location *"
                value={form.location}
                onChange={(e) => setForm({ ...form, location: e.target.value })}
              />
              <input
                className="form-control"
                type="text"
                required
                placeholder="City *"
                value={form.city}
                onChange={(e) => setForm({ ...form, city: e.target.value })}
              />
            </div>
            <div className="grid-2">
              <input
                className="form-control"
                type="number"
                step="0.01"
                min="0"
                placeholder="Total Area"
                value={form.total_area}
                onChange={(e) => setForm({ ...form, total_area: e.target.value })}
              />
              <input
                className="form-control"
                type="text"
                placeholder="Unit"
                value={form.area_unit}
                onChange={(e) => setForm({ ...form, area_unit: e.target.value })}
              />
            </div>
            <textarea
              className="form-control"
              rows={3}
              placeholder="Project description"
              value={form.description}
              onChange={(e) => setForm({ ...form, description: e.target.value })}
            />
            <button className="btn btn-primary" type="submit">
              Save Project
            </button>
          </form>
        </div>

        <div className="panel">
          <h2 className="section-title" style={{ marginBottom: 12 }}>
            Existing Projects
          </h2>
          <form
            className="admin-filters"
            onSubmit={(e) => {
              e.preventDefault();
              loadProjects(q, statusFilter);
            }}
          >
            <input
              type="text"
              value={q}
              onChange={(e) => setQ(e.target.value)}
              placeholder="Search code, name, city..."
            />
            <select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
              <option value="">All Statuses</option>
              <option value="Active">Active</option>
              <option value="Completed">Completed</option>
            </select>
            <button className="btn btn-primary" type="submit">
              Filter
            </button>
          </form>

          <div className="table-wrap">
            <table className="table">
              <thead>
                <tr>
                  <th>Code</th>
                  <th>Name</th>
                  <th>City</th>
                  <th>Area</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {projects.length === 0 ? (
                  <tr>
                    <td colSpan={5} className="muted">
                      No projects found.
                    </td>
                  </tr>
                ) : (
                  projects.map((p) => (
                    <tr key={p.id}>
                      <td>{p.project_code}</td>
                      <td>
                        <strong>{p.project_name}</strong>
                        <div className="muted" style={{ fontSize: 12 }}>
                          {p.location}
                        </div>
                      </td>
                      <td>{p.city}</td>
                      <td>
                        {p.total_area} {p.area_unit}
                      </td>
                      <td>
                        <span className="badge-soft">{p.project_status}</span>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
}