import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { apiRequest } from "../../api/client";
import "../../styles/admin_style.css";

export default function UserDetailPage() {
  const { id } = useParams();
  const [user, setUser] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    (async () => {
      try {
        const res = await apiRequest(`/api/admin/users/${id}`);
        setUser(res.user);
      } catch (err) {
        setError(err.message);
      }
    })();
  }, [id]);

  if (!user) return <div className="admin-container">{error || "Loading user..."}</div>;

  return (
    <div className="admin-container">
      <div className="page-heading">
        <div>
          <span className="eyebrow">User Profile</span>
          <h1 className="admin-title">{user.full_name}</h1>
        </div>
        <div className="row-actions">
          <Link className="btn btn-primary" to={`/admin/users/${user.id}/edit`}>
            Edit
          </Link>
          <Link className="btn btn-outline" to="/admin/users">
            Back to Users
          </Link>
        </div>
      </div>

      <div className="panel" style={{ maxWidth: 680, display: "grid", gap: 10 }}>
        <p>
          <strong>Email:</strong> {user.email}
        </p>
        <p>
          <strong>Phone:</strong> {user.phone || "—"}
        </p>
        <p>
          <strong>Role:</strong> {user.role}
        </p>
        <p>
          <strong>Auth Provider:</strong> {user.auth_provider}
        </p>
        <p>
          <strong>Status:</strong> <span className="badge-soft">{user.approval_status}</span>
        </p>
      </div>
    </div>
  );
}