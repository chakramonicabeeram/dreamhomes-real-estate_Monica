import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import api from "../services/api";
import "./Navbar.css";

const STAFF_ROLES = new Set([
  "super_admin",
  "admin",
  "sales_manager",
  "sales_agent",
  "accounts_exec",
  "doc_exec",
  "site_coordinator",
]);

function dashboardForRole(role) {
  const normalized = (role || "customer").toLowerCase();
  if (STAFF_ROLES.has(normalized)) return "/admin/dashboard";
  if (normalized === "broker") return "/broker/dashboard";
  return "/customer/dashboard";
}

export default function Navbar() {
  const navigate = useNavigate();
  const [user, setUser] = useState(null);
  const [checking, setChecking] = useState(true);
  const [menuOpen, setMenuOpen] = useState(false);

  const loadUser = useCallback(async () => {
    try {
      const result = await api.get("/auth/me");
      setUser(result.user || null);
    } catch {
      setUser(null);
    } finally {
      setChecking(false);
    }
  }, []);

  useEffect(() => {
    let active = true;

    async function syncSession() {
      try {
        const result = await api.get("/auth/me");
        if (active) setUser(result.user || null);
      } catch {
        if (active) setUser(null);
      } finally {
        if (active) setChecking(false);
      }
    }

    syncSession();

    const onAuthChange = () => {
      void loadUser();
    };

    window.addEventListener("auth-changed", onAuthChange);
    window.addEventListener("dh:unauthorized", onAuthChange);

    return () => {
      active = false;
      window.removeEventListener("auth-changed", onAuthChange);
      window.removeEventListener("dh:unauthorized", onAuthChange);
    };
  }, [loadUser]);

  async function handleLogout() {
    try {
      await api.post("/auth/logout");
    } catch {
      // Clear local session even if request fails
    }
    localStorage.removeItem("dh_token");
    setUser(null);
    setMenuOpen(false);
    window.dispatchEvent(new Event("auth-changed"));
    navigate("/login");
  }

  return (
    <header className="main-navbar">
      <Link to="/" className="navbar-brand" onClick={() => setMenuOpen(false)}>
        <span className="brand-icon">⌂</span>
        <span>DreamHomes</span>
      </Link>

      <button
        type="button"
        className="navbar-toggle"
        aria-label="Toggle navigation"
        aria-expanded={menuOpen}
        onClick={() => setMenuOpen((open) => !open)}
      >
        ☰
      </button>

      <nav className={`navbar-links ${menuOpen ? "active" : ""}`}>
        <Link to="/" onClick={() => setMenuOpen(false)}>Home</Link>
        <Link to="/properties" onClick={() => setMenuOpen(false)}>Properties</Link>

        {!checking && user && (
          <>
            <Link to={dashboardForRole(user.role)} onClick={() => setMenuOpen(false)}>
              Dashboard
            </Link>
            <span style={{ color: "#e5eaf0", fontSize: 14 }}>
              {user.full_name || user.email}
            </span>
            <button type="button" className="navbar-logout" onClick={handleLogout}>
              Logout
            </button>
          </>
        )}

        {!checking && !user && (
          <>
            <Link to="/login" onClick={() => setMenuOpen(false)}>Login</Link>
            <Link to="/register" className="navbar-register" onClick={() => setMenuOpen(false)}>
              Register
            </Link>
          </>
        )}
      </nav>
    </header>
  );
}