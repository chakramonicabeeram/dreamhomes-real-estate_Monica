import { useEffect, useState } from "react";
import { apiRequest } from "../../api/client";
import { useAuth } from "../../context/AuthContext";
import "../../styles/admin_style.css";

export default function ProfilePage() {
  const { refreshUser } = useAuth();
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [phone, setPhone] = useState("");
  const [photoFile, setPhotoFile] = useState(null);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    (async () => {
      try {
        const res = await apiRequest("/api/auth/profile");
        const u = res.user;
        setFullName(u.full_name || "");
        setEmail(u.email || "");
        setPhone(u.phone || "");
      } catch (err) {
        setError(err.message);
      }
    })();
  }, []);

  async function handleSubmit(e) {
    e.preventDefault();
    setMessage("");
    setError("");
    try {
      const fd = new FormData();
      fd.append("full_name", fullName);
      fd.append("phone", phone);
      if (photoFile) fd.append("profile_photo", photoFile);

      const res = await apiRequest("/api/auth/profile", { method: "POST", body: fd });
      setMessage(res.message);
      await refreshUser();
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div className="admin-container">
      <div className="page-heading">
        <div>
          <span className="eyebrow">Account</span>
          <h1 className="admin-title">My Profile</h1>
        </div>
      </div>

      {message && <div className="alert alert-success">{message}</div>}
      {error && <div className="alert alert-danger">{error}</div>}

      <form
        className="panel"
        onSubmit={handleSubmit}
        style={{ maxWidth: 600, display: "grid", gap: 14 }}
      >
        <div>
          <label>Full Name *</label>
          <input
            className="form-control"
            type="text"
            required
            minLength={2}
            value={fullName}
            onChange={(e) => setFullName(e.target.value)}
          />
        </div>
        <div>
          <label>Email</label>
          <input className="form-control" type="email" value={email} disabled />
        </div>
        <div>
          <label>Phone</label>
          <input
            className="form-control"
            type="tel"
            value={phone}
            onChange={(e) => setPhone(e.target.value)}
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
          Update Profile
        </button>
      </form>
    </div>
  );
}