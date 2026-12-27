import { useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { apiRequest } from "../../api/client";
import { useAuth } from "../../context/AuthContext";

export default function GoogleCallbackPage() {
  const navigate = useNavigate();
  const { refreshUser } = useAuth();

  useEffect(() => {
    let active = true;
    (async () => {
      try {
        const data = await apiRequest("/api/auth/me");
        if (!active) return;
        await refreshUser();
        if (data.user) {
          navigate(data.redirect_to || "/dashboard", { replace: true });
        } else {
          navigate("/login", { replace: true });
        }
      } catch {
        if (active) navigate("/login", { replace: true });
      }
    })();
    return () => {
      active = false;
    };
  }, [navigate, refreshUser]);

  return <div style={{ padding: 24 }}>Completing Google sign-in...</div>;
}