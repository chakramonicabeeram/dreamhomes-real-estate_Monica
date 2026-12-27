from functools import wraps
from flask import jsonify, redirect, request, session, url_for


def role_required(*allowed_roles):
    normalized_roles = {str(r).strip().lower() for r in allowed_roles if r}

    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            user_id = session.get("user_id")
            if not user_id:
                if request.path.startswith("/api/"):
                    return jsonify({"error": "Authentication required."}), 401
                return redirect(url_for("auth.login"))

            if normalized_roles:
                current_role = str(session.get("role") or "").strip().lower()
                if current_role not in normalized_roles:
                    if request.path.startswith("/api/"):
                        return jsonify({"error": "Forbidden."}), 403
                    return redirect(url_for("property.home"))

            return fn(*args, **kwargs)

        return wrapper

    return decorator


from .admin import admin_bp
from .api_admin import api_admin_bp
from .api_auth import api_auth_bp
from .api_portal import api_portal_bp
from .auth import auth_bp
from .customer import customer_bp
from .property import property_bp

__all__ = [
    "role_required",
    "admin_bp",
    "api_admin_bp",
    "api_auth_bp",
    "api_portal_bp",
    "auth_bp",
    "customer_bp",
    "property_bp",
]