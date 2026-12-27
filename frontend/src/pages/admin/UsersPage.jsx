import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { apiRequest } from "../../api/client";
import "../../styles/admin_style.css";

export default function UsersPage() {
  const [users, setUsers] = useState([]);
  const [roleChoices, setRoleChoices] = useState([]);
  const [approvalChoices, setApprovalChoices] = useState([]);
  const [roleFilter, setRoleFilter] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [q, setQ] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  async function loadUsers() {
    setError("");
    const params = new URLSearchParams();
    if (roleFilter) params.set("role", roleFilter);
    if (statusFilter) params.set("status", statusFilter);
    if (q.trim()) params.set("q", q.trim());

    try {
      const data = await apiRequest(`/api/admin/users?${params.toString()}`);
      setUsers(data.users || []);
      setRoleChoices(data.role_choices || []);
      setApprovalChoices(data.approval_choices || []);
    } catch (err) {
      setError(err.message);
    }
  }

  useEffect(() => {
    loadUsers();
  }, [roleFilter, statusFilter]);

  async function handleStatusChange(userId, nextStatus) {
    setMessage("");
    setError("");
    try {
      const res = await apiRequest(`/api/admin/users/${userId}/status/${nextStatus}`, {
        method: "POST",
      });
      setMessage(res.message);
      await loadUsers();
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div className="admin-container">
      <div className="page-header">
        <h2>Users Management</h2>
        <Link to="/admin/users/new" className="btn btn-primary">
          + Add User
        </Link>
      </div>

      {message && <div className="alert alert-success">{message}</div>}
      {error && <div className="alert alert-danger">{error}</div>}

      <form
        className="filter-bar"
        onSubmit={(e) => {
          e.preventDefault();
          loadUsers();
        }}
      >
        <input
          type="text"
          placeholder="Search name, email, phone..."
          value={q}
          onChange={(e) => setQ(e.target.value)}
        />
        <select value={roleFilter} onChange={(e) => setRoleFilter(e.target.value)}>
          <option value="">All Roles</option>
          {roleChoices.map((r) => (
            <option key={r} value={r}>
              {r}
            </option>
          ))}
        </select>
        <select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
          <option value="">All Statuses</option>
          {approvalChoices.map((s) => (
            <option key={s} value={s}>
              {s}
            </option>
          ))}
        </select>
        <button type="submit" className="btn btn-secondary">
          Filter
        </button>
      </form>

      <table className="admin-table">
        <thead>
          <tr>
            <th>Name</th>
            <th>Email</th>
            <th>Role</th>
            <th>Status</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {users.map((u) => (
            <tr key={u.id}>
              <td>{u.full_name}</td>
              <td>{u.email}</td>
              <td>{u.role}</td>
              <td>{u.approval_status}</td>
              <td className="actions-cell">
                <button
                  type="button"
                  className="btn btn-sm"
                  onClick={() => handleStatusChange(u.id, "approved")}
                >
                  Approve
                </button>
                <button
                  type="button"
                  className="btn btn-sm"
                  onClick={() => handleStatusChange(u.id, "hold")}
                >
                  Hold
                </button>
                <button
                  type="button"
                  className="btn btn-sm"
                  onClick={() => handleStatusChange(u.id, "rejected")}
                >
                  Reject
                </button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}