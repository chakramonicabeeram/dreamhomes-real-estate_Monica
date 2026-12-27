import { useState } from "react";
import { Link } from "react-router-dom";
import { apiRequest } from "../../api/client";
import "../../styles/auth_style.css";

export default function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(e) {
    e.preventDefault();
    setMessage("");
    setError("");
    setSubmitting(true);
    try {
      const res = await apiRequest("/api/auth/forgot-password", {
        method: "POST",
        body: JSON.stringify({ email }),
      });
      setMessage(res.message);
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="auth-box panel">
      <span className="eyebrow">Account Recovery</span>
      <h1 className="section-title" style={{ fontSize: 28, marginBottom: 6 }}>
        Forgot Password
      </h1>
      <p className="muted" style={{ marginTop: 0 }}>
        Enter your registered email address and we will send you a password reset link.
      </p>

      {message && <div className="alert alert-info">{message}</div>}
      {error && <div className="alert alert-danger">{error}</div>}

      <form onSubmit={handleSubmit} style={{ display: "grid", gap: 14 }}>
        <div>
          <label htmlFor="email">Email Address *</label>
          <input
            id="email"
            className="form-control"
            type="email"
            required
            placeholder="you@example.com"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
          />
        </div>

        <button className="btn btn-primary" type="submit" disabled={submitting}>
          {submitting ? "Sending..." : "Send Reset Link"}
        </button>
      </form>

      <p className="muted" style={{ marginTop: 16, textAlign: "center" }}>
        <Link to="/login">Back to Sign In</Link>
      </p>
    </div>
  );
}