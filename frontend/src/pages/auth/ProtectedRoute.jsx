import { useEffect, useState } from "react";
import { Navigate } from "react-router-dom";
import api from "../../services/api";

export function ProtectedRoute({ allowedRoles, children }) {
  const [state, setState] = useState({ loading: true, user: null });

  useEffect(() => {
    let active = true;

    api
      .get("/auth/me")
      .then((res) => {
        if (active) setState({ loading: false, user: res.user || null });
      })
      .catch(() => {
        if (active) setState({ loading: false, user: null });
      });

    return () => {
      active = false;
    };
  }, []);

  if (state.loading) {
    return <div className="page-container">Checking session...</div>;
  }

  if (!state.user) {
    return <Navigate to="/login" replace />;
  }

  const role = (state.user.role || "customer").toLowerCase();
  if (allowedRoles && !allowedRoles.includes(role)) {
    return <Navigate to="/" replace />;
  }

  return children;
}

export default ProtectedRoute;