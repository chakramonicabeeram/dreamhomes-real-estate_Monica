import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { apiRequest } from "../../api/client";
import "../../styles/admin_style.css";

const DEFAULT_ROLES = [
  "super_admin",
  "admin",
  "sales_manager",
  "sales_agent",
  "accounts_exec",
  "doc_exec",
  "site_coordinator",
  "broker",
  "customer",
];

const DEFAULT_STATUSES = ["pending", "approved", "hold", "rejected"];

export default function UserFormPage() {
  const { id } = useParams();
  const isEdit = Boolean(id);
  const navigate = useNavigate();

  const [roleChoices, setRoleChoices] = useState(DEFAULT_ROLES);
  const [approvalChoices, setApprovalChoices] = useState(DEFAULT_STATUSES);
  const [form, setForm] = useState({
    full_name: "",
    email: "",
    phone: "",
    role: "customer",
    approval_status: "approved",
    password: "",
  });
  const [photoFile, setPhotoFile] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    (async () => {
      try {
        const meta = await apiRequest("/api/admin/users");
        if (meta.role_choices?.length) setRoleChoices(meta.role_choices);
        if (meta.approval_choices?.length) setApprovalChoices(meta.approval_choices);

        if (isEdit) {
          const res = await apiRequest(`/api/admin/users/${id}`);
          const u = res.user;
          setForm({
            full_name: u.full_name || "",
            email: u.email || "",
            phone: u.phone || "",
            role: u.role || "customer",
            approval_status: u.approval_status || "pending",
            password: "",
          });
        }
      } catch (err) {
        setError(err.message);
      }
    })();
  }, [id, isEdit]);

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    try {
      const fd = new FormData();
      Object.entries(form).forEach(([k, v]) => fd.append(k, v));
      if (photoFile) fd.append("profile_photo", photoFile);

      const endpoint = isEdit ? `/api/admin/users/${id}` : "/api/admin/users";
      const method = isEdit ? "PUT" : "POST";
      const res = await apiRequest(endpoint, { method, body: fd });
      const userId = res.user?.id || id;
      navigate(`/admin/users/${userId}`, { replace: true });
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div className="admin-container">
      <div className="page-heading">
        <div>
          <span className="eyebrow">User Management</span>
          <h1 className="admin-title">{isEdit ? "Edit User" : "Add User"}</h1>
        </div>
        <Link className="btn btn-outline" to="/admin/users">
          Back to Users
        </Link>
      </div>

      {error && <div className="alert alert-danger">{error}</div>}

      <form
        className="panel"
        onSubmit={handleSubmit}
        style={{ maxWidth: 640, display: "grid", gap: 14 }}
      >
        <div>
          <label>Full Name *</label>
          <input
            className="form-control"
            type="text"
            required
            minLength={2}
            value={form.full_name}
            onChange={(e) => setForm({ ...form, full_name: e.target.value })}
          />
        </div>
        <div>
          <label>Email *</label>
          <input
            className="form-control"
            type="email"
            required
            value={form.email}
            onChange={(e) => setForm({ ...form, email: e.target.value })}
          />
        </div>
        <div>
          <label>Phone</label>
          <input
            className="form-control"
            type="tel"
            value={form.phone}
            onChange={(e) => setForm({ ...form, phone: e.target.value })}
          />
        </div>
        <div className="grid-2">
          <div>
            <label>Role *</label>
            <select
              className="form-select"
              required
              value={form.role}
              onChange={(e) => setForm({ ...form, role: e.target.value })}
            >
              {roleChoices.map((r) => (
                <option key={r} value={r}>
                  {r.replaceAll("_", " ").replace(/\b\w/g, (c) => c.toUpperCase())}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label>Approval Status *</label>
            <select
              className="form-select"
              required
              value={form.approval_status}
              onChange={(e) => setForm({ ...form, approval_status: e.target.value })}
            >
              {approvalChoices.map((s) => (
                <option key={s} value={s}>
                  {s.replace(/\b\w/g, (c) => c.toUpperCase())}
                </option>
              ))}
            </select>
          </div>
        </div>
        <div>
          <label>
            Password {isEdit ? "(leave blank to keep)" : "(optional for Google-only users)"}
          </label>
          <input
            className="form-control"
            type="password"
            minLength={6}
            value={form.password}
            onChange={(e) => setForm({ ...form, password: e.target.value })}
          />
        </div>
        <div>
          <label>Profile Photo</label>
          <input
            className="form-control"
            type="file"
            accept=".png,.jpg,.jpeg,.webp"
            onChange={(e) => setPhotoFile(e.target.files?.[0] || null)}
          />
        </div>
        <button className="btn btn-primary" type="submit">
          {isEdit ? "Save Changes" : "Create User"}
        </button>
      </form>
    </div>
  );
}