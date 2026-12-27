import { Navigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

export const STAFF_ROLES = [
  "super_admin",
  "admin",
  "sales_manager",
  "sales_agent",
  "accounts_exec",
  "doc_exec",
  "site_coordinator",
];

export const ALL_ROLES = [...STAFF_ROLES, "broker", "customer"];

export default function RoleRoute({ allowedRoles = ALL_ROLES, children }) {
  const { user, loading } = useAuth();

  if (loading) {
    return <div style={{ padding: 24 }}>Loading session...</div>;
  }

  if (!user) {
    return <Navigate to="/login" replace />;
  }

  const role = (user.role || "customer").toLowerCase();
  if (!allowedRoles.includes(role)) {
    if (STAFF_ROLES.includes(role)) return <Navigate to="/admin/dashboard" replace />;
    if (role === "broker") return <Navigate to="/broker/dashboard" replace />;
    return <Navigate to="/dashboard" replace />;
  }

  return children;
}