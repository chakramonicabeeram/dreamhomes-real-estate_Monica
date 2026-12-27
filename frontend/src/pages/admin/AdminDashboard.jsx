import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { apiRequest } from "../../api/client";
import { useAuth } from "../../context/AuthContext";
import "../../styles/admin_style.css";

export default function AdminDashboardPage() {
  const { user } = useAuth();
  const role = (user?.role || "").toLowerCase();
  const isAdmin = role === "super_admin" || role === "admin";

  const [data, setData] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    (async () => {
      try {
        const res = await apiRequest("/api/admin/dashboard");
        setData(res);
      } catch (err) {
        setError(err.message);
      }
    })();
  }, []);

  const stats = data?.stats || {};
  const emails = data?.recent_emails || [];

  return (
    <div className="admin-container">
      <div className="page-heading">
        <div>
          <span className="eyebrow">Operations Overview</span>
          <h1 className="admin-title">Admin Dashboard</h1>
        </div>
        <div className="row-actions">
          <Link className="btn btn-gold" to="/properties/create">
            Add Property
          </Link>
          <Link className="btn btn-outline" to="/admin/projects">
            Projects
          </Link>
          <Link className="btn btn-outline" to="/admin/bookings">
            Bookings
          </Link>
          {isAdmin && (
            <>
              <Link className="btn btn-primary" to="/admin/users">
                Manage Users
              </Link>
              <Link className="btn btn-outline" to="/admin/roles">
                Roles
              </Link>
            </>
          )}
        </div>
      </div>

      {error && <div className="alert alert-danger">{error}</div>}

      <div className="grid-4" style={{ marginBottom: 18 }}>
        <div className="stat-card">
          <small>Total Properties</small>
          <strong>{stats.total_properties ?? 0}</strong>
        </div>
        <div className="stat-card">
          <small>Available Units</small>
          <strong>{stats.available ?? 0}</strong>
        </div>
        <div className="stat-card">
          <small>Reserved / Pending</small>
          <strong>{stats.reserved ?? 0}</strong>
        </div>
        <div className="stat-card">
          <small>Sold Units</small>
          <strong>{stats.sold ?? 0}</strong>
        </div>
      </div>

      <div className="grid-4" style={{ marginBottom: 20 }}>
        <div className="stat-card">
          <small>Registered Users</small>
          <strong>{data?.users_count ?? 0}</strong>
        </div>
        <div className="stat-card">
          <small>Active Projects</small>
          <strong>{data?.projects_count ?? 0}</strong>
        </div>
        <div className="stat-card">
          <small>Total Bookings</small>
          <strong>{stats.total_bookings ?? 0}</strong>
        </div>
        <div className="stat-card">
          <small>Total Leads</small>
          <strong>{stats.total_leads ?? 0}</strong>
        </div>
      </div>

      <div className="panel">
        <h2 className="section-title" style={{ marginBottom: 12 }}>
          Recent Automatic Email Logs
        </h2>
        <div className="table-wrap">
          <table className="table">
            <thead>
              <tr>
                <th>Recipient</th>
                <th>Subject</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {emails.length === 0 ? (
                <tr>
                  <td colSpan={3} className="muted">
                    No email logs yet.
                  </td>
                </tr>
              ) : (
                emails.map((e) => (
                  <tr key={e.id}>
                    <td>{e.recipient}</td>
                    <td>{e.subject}</td>
                    <td>
                      <span className="badge-soft">{e.status}</span>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}