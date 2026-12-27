import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { apiRequest } from "../../api/client";
import "../../styles/auth_style.css";

const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:5000";

export default function RegisterPage() {
  const navigate = useNavigate();
  const [form, setForm] = useState({
    full_name: "",
    email: "",
    phone: "",
    role: "customer",
    password: "",
  });
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(e) {
    e.preventDefault();
    setMessage("");
    setError("");
    setSubmitting(true);
    try {
      const res = await apiRequest("/api/auth/register", {
        method: "POST",
        body: JSON.stringify(form),
      });
      setMessage(res.message);
      setTimeout(() => navigate("/login", { replace: true }), 900);
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="auth-box panel">
      <span className="eyebrow">Get Started</span>
      <h1 className="section-title" style={{ fontSize: 28, marginBottom: 6 }}>
        Create Your Account
      </h1>
      <p className="muted" style={{ marginTop: 0 }}>
        Or skip manual registration and{" "}
        <a href={`${API_BASE}/auth/google?client=react`}>continue with Google Mail</a>.
      </p>

      {message && <div className="alert alert-success">{message}</div>}
      {error && <div className="alert alert-danger">{error}</div>}

      <form onSubmit={handleSubmit} style={{ display: "grid", gap: 14, marginTop: 14 }}>
        <div>
          <label htmlFor="reg-full-name">Full Name *</label>
          <input
            id="reg-full-name"
            className="form-control"
            type="text"
            required
            minLength={2}
            placeholder="Full Name"
            value={form.full_name}
            onChange={(e) => setForm({ ...form, full_name: e.target.value })}
          />
        </div>

        <div>
          <label htmlFor="reg-email">Email Address *</label>
          <input
            id="reg-email"
            className="form-control"
            type="email"
            required
            placeholder="you@example.com"
            value={form.email}
            onChange={(e) => setForm({ ...form, email: e.target.value })}
          />
        </div>

        <div>
          <label htmlFor="reg-phone">Mobile Number</label>
          <input
            id="reg-phone"
            className="form-control"
            type="tel"
            placeholder="Phone number"
            value={form.phone}
            onChange={(e) => setForm({ ...form, phone: e.target.value })}
          />
        </div>

        <div>
          <label htmlFor="reg-role">Account Role *</label>
          <select
            id="reg-role"
            className="form-select"
            required
            value={form.role}
            onChange={(e) => setForm({ ...form, role: e.target.value })}
          >
            <option value="customer">Customer</option>
            <option value="broker">Broker</option>
          </select>
        </div>

        <div>
          <label htmlFor="reg-password">Password *</label>
          <input
            id="reg-password"
            className="form-control"
            type="password"
            required
            minLength={6}
            placeholder="At least 6 characters"
            value={form.password}
            onChange={(e) => setForm({ ...form, password: e.target.value })}
          />
        </div>

        <button className="btn btn-gold" type="submit" disabled={submitting}>
          {submitting ? "Registering..." : "Register"}
        </button>
      </form>

      <p className="muted" style={{ marginTop: 16, fontSize: 13 }}>
        Already have an account? <Link to="/login">Sign in</Link>
      </p>
    </div>
  );
}