import { useEffect, useState } from "react";
import { apiRequest } from "../../api/client";
import "../../styles/admin_style.css";

export default function RolesPage() {
  const [roles, setRoles] = useState([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    (async () => {
      try {
        const data = await apiRequest("/api/admin/roles");
        setRoles(data.roles || []);
      } catch (err) {
        setError(err.message);
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  if (loading) return <div className="admin-container">Loading roles...</div>;

  return (
    <div className="admin-container">
      <h2>Roles &amp; Permissions (9 Roles)</h2>
      {error && <div className="alert alert-danger">{error}</div>}

      <div className="roles-grid">
        {roles.map((r) => (
          <div key={r.key} className="role-card">
            <div className="role-card-header">
              <h3>{r.title}</h3>
              <span className="badge">{r.key}</span>
            </div>
            <p>{r.description}</p>
            <div className="role-permissions">
              {(r.permissions || []).map((perm) => (
                <span key={perm} className="perm-chip">
                  {perm}
                </span>
              ))}
            </div>
            <div className="role-count">Users assigned: {r.user_count}</div>
          </div>
        ))}
      </div>
    </div>
  );
}