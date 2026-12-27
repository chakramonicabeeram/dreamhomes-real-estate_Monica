import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import api from "../../services/api";

export default function LoginPage() {
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const res = await api.post("/auth/login", { email, password });
      const user = res?.user || res?.data?.user || res;
      const role = String(user?.role || "").toLowerCase();

      if (["admin", "super_admin", "sales_manager"].includes(role)) {
        navigate("/admin/dashboard", { replace: true });
      } else if (role === "broker") {
        navigate("/broker/dashboard", { replace: true });
      } else {
        navigate("/dashboard", { replace: true });
      }
    } catch (err) {
      setError(err?.message || "Invalid email or password.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="portal-wrap">
      <div className="auth-box panel">
        <span className="eyebrow">Account Access</span>
        <h1 className="section-title" style={{ fontSize: 28, marginBottom: 6 }}>
          Sign In to Dream Homes
        </h1>
        <p className="muted" style={{ marginTop: 0 }}>
          Use Google Mail for instant login without creating a password, or sign in
          with email.
        </p>

        <div style={{ margin: "14px 0" }}>
          <a
            className="btn btn-gold"
            style={{ width: "100%" }}
            href="http://127.0.0.1:5000/auth/google"
          >
            Continue with Google Mail
          </a>
        </div>

        <hr
          style={{
            border: 0,
            borderTop: "1px solid var(--border)",
            margin: "16px 0",
          }}
        />

        <form onSubmit={handleSubmit} style={{ display: "grid", gap: 14 }}>
          <div>
            <label htmlFor="login-email">Email Address *</label>
            <input
              id="login-email"
              className="form-control"
              type="email"
              name="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
              placeholder="you@example.com"
            />
          </div>
          <div>
            <div
              style={{
                display: "flex",
                justifyContent: "space-between",
                alignItems: "center",
                gap: 8,
              }}
            >
              <label htmlFor="login-password" style={{ margin: 0 }}>
                Password *
              </label>
              <Link
                to="/forgot-password"
                style={{
                  color: "var(--gold-dark)",
                  fontSize: 13,
                  fontWeight: 600,
                }}
              >
                Forgot password?
              </Link>
            </div>
            <input
              id="login-password"
              className="form-control"
              type="password"
              name="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
              minLength={6}
              placeholder="Enter your password"
            />
          </div>

          {error && <div className="flash-item flash-danger">{error}</div>}

          <button className="btn btn-primary" type="submit" disabled={loading}>
            {loading ? "Signing In..." : "Sign In"}
          </button>
        </form>

        <p className="muted" style={{ marginTop: 16, fontSize: 13 }}>
          New to Dream Homes?{" "}
          <Link
            to="/register"
            style={{ color: "var(--gold-dark)", fontWeight: 700 }}
          >
            Create an account
          </Link>
        </p>
      </div>
    </div>
  );
}