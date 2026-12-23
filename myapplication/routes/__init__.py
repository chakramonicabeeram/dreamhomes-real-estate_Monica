
from functools import wraps

from flask import flash, redirect, render_template, session, url_for


ADMIN_ROLES = {
    "super_admin",
    "admin",
    "sales_manager",
    "sales_agent",
    "accounts_exec",
    "doc_exec",
    "site_coordinator",
}


def role_required(*allowed_roles):
    normalized_roles = {
        role.strip().lower()
        for role in allowed_roles
        if role
    }

    def decorator(view_func):
        @wraps(view_func)
        def wrapped_view(*args, **kwargs):
            user_id = session.get("user_id")

            if not user_id:
                flash("Please sign in to continue.", "warning")
                return redirect(url_for("auth.login"))

            current_role = (
                session.get("role") or "customer"
            ).strip().lower()

            approval_status = (
                session.get("approval_status") or "approved"
            ).strip().lower()

            if (
                current_role != "customer"
                and current_role not in ADMIN_ROLES
                and approval_status != "approved"
            ):
                flash(
                    f"Your account is currently '{approval_status}'. "
                    "Please contact the administrator.",
                    "warning",
                )
                return redirect(url_for("auth.login"))

            if normalized_roles and current_role not in normalized_roles:
                try:
                    return render_template("errors/403.html"), 403
                except Exception:
                    flash(
                        "You are not authorized to access this page.",
                        "danger",
                    )
                    return redirect(url_for("property.home"))

            return view_func(*args, **kwargs)

        return wrapped_view

    return decorator


from myapplication.routes.admin import admin_bp
from myapplication.routes.auth import auth_bp
from myapplication.routes.customer import customer_bp
from myapplication.routes.property import property_bp
from myapplication.routes.api import api_bp


__all__ = [
    "ADMIN_ROLES",
    "role_required",
    "admin_bp",
    "auth_bp",
    "customer_bp",
    "property_bp",
    "api_bp",
]
