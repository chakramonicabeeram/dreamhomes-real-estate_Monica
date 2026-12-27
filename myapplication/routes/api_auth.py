import os
import re
import uuid

from flask import Blueprint, current_app, jsonify, request, session
from werkzeug.utils import secure_filename

from extensions import db
from models import User
from myapplication.routes.auth import (
    ALLOWED_PHOTO_EXTENSIONS,
    EMAIL_RE,
    _generate_reset_token,
    _log_audit,
    _start_session,
    _verify_reset_token,
)
from myapplication.services.mailer import send_auto_email

api_auth_bp = Blueprint("api_auth", __name__, url_prefix="/api/auth")

STAFF_ROLES = {
    "super_admin",
    "admin",
    "sales_manager",
    "sales_agent",
    "accounts_exec",
    "doc_exec",
    "site_coordinator",
}


def _serialize_user(user: User):
    role = (user.role or "customer").lower()
    approval_status = (
        "approved" if role == "customer" else (user.approval_status or "pending").lower()
    )
    avatar_url = None
    if user.profile_photo:
        avatar_url = f"/static/{user.profile_photo.lstrip('/')}"
    return {
        "id": user.id,
        "full_name": user.full_name,
        "email": user.email,
        "phone": user.phone or "",
        "role": role,
        "approval_status": approval_status,
        "is_active": bool(user.is_active),
        "auth_provider": user.auth_provider or "local",
        "profile_photo": user.profile_photo,
        "avatar_url": avatar_url,
    }


def _default_route_for_role(role: str) -> str:
    role = (role or "customer").lower()
    if role in STAFF_ROLES:
        return "/admin/dashboard"
    if role == "broker":
        return "/broker/dashboard"
    return "/dashboard"


@api_auth_bp.get("/me")
def me():
    user_id = session.get("user_id")
    if not user_id:
        return jsonify({"user": None, "redirect_to": "/login"}), 200

    user = db.session.get(User, user_id)
    if not user or not user.is_active:
        session.clear()
        return jsonify({"user": None, "redirect_to": "/login"}), 200

    role = (user.role or "customer").lower()
    approval_status = (
        "approved" if role == "customer" else (user.approval_status or "pending").lower()
    )
    if role != "customer" and approval_status != "approved":
        session.clear()
        return jsonify({"user": None, "redirect_to": "/login"}), 200

    return jsonify(
        {
            "user": _serialize_user(user),
            "redirect_to": _default_route_for_role(role),
        }
    ), 200


@api_auth_bp.post("/login")
def api_login():
    data = request.get_json(silent=True) or request.form
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    if not email or not EMAIL_RE.match(email) or not password:
        return jsonify({"error": "Please enter a valid email address and password."}), 400

    user = User.query.filter_by(email=email).first()
    if not user or not user.check_password(password):
        return jsonify({"error": "Invalid email or password."}), 401

    role = (user.role or "customer").lower()
    status = (user.approval_status or "pending").lower()
    if not user.is_active:
        return jsonify({"error": "Your account is deactivated. Please contact the administrator."}), 403
    if role != "customer" and status != "approved":
        return jsonify(
            {"error": f"Your account is currently '{status}'. Please contact the administrator."}
        ), 403

    _start_session(user)
    _log_audit(user.id, "LOGIN_LOCAL", "User", user.id, f"Email: {user.email}")
    db.session.commit()

    return jsonify(
        {
            "message": f"Welcome back, {user.full_name}!",
            "user": _serialize_user(user),
            "redirect_to": _default_route_for_role(role),
        }
    ), 200


@api_auth_bp.post("/register")
def api_register():
    data = request.get_json(silent=True) or request.form
    full_name = (data.get("full_name") or "").strip()
    email = (data.get("email") or "").strip().lower()
    mobile = (data.get("mobile") or data.get("phone") or "").strip()
    role = (data.get("role") or "customer").strip().lower()
    password = data.get("password") or ""

    if role not in ("customer", "broker"):
        role = "customer"

    if not full_name or len(full_name) < 2:
        return jsonify({"error": "Full name must be at least 2 characters."}), 400
    if not email or not EMAIL_RE.match(email):
        return jsonify({"error": "Please enter a valid email address."}), 400
    if len(password) < 6:
        return jsonify({"error": "Password must be at least 6 characters."}), 400
    if User.query.filter_by(email=email).first():
        return jsonify({"error": "An account with this email already exists."}), 409

    approval_status = "approved" if role == "customer" else "pending"
    user = User(
        full_name=full_name,
        email=email,
        phone=mobile or None,
        role=role,
        auth_provider="local",
        approval_status=approval_status,
        is_active=True,
    )
    user.set_password(password)
    db.session.add(user)
    db.session.flush()

    _log_audit(user.id, "REGISTER", "User", user.id, f"Role: {role}")
    if approval_status == "approved":
        send_auto_email(
            user.email,
            "DreamHomes CRM - Account Active",
            f"Hi {user.full_name},\n\nYour {role} account is active. You can sign in now.",
        )
        msg = "Registration complete! You can sign in now."
    else:
        send_auto_email(
            user.email,
            "DreamHomes CRM - Registration Received",
            f"Hi {user.full_name},\n\nYour {role} registration is pending administrator approval.",
        )
        msg = "Registration submitted! Waiting for admin approval before login."
    db.session.commit()

    return jsonify({"message": msg, "approval_status": approval_status}), 201


@api_auth_bp.post("/forgot-password")
def api_forgot_password():
    data = request.get_json(silent=True) or request.form
    email = (data.get("email") or "").strip().lower()
    if not email or not EMAIL_RE.match(email):
        return jsonify({"error": "Please enter a valid email address."}), 400

    user = User.query.filter_by(email=email).first()
    if user and user.is_active:
        token = _generate_reset_token(user)
        frontend_origin = current_app.config.get("FRONTEND_URL", "http://localhost:5173").rstrip("/")
        reset_url = f"{frontend_origin}/reset-password/{token}"
        send_auto_email(
            user.email,
            "DreamHomes CRM - Password Reset Request",
            (
                f"Hi {user.full_name},\n\n"
                "We received a request to reset your password. Use the link below within 1 hour:\n"
                f"{reset_url}\n\n"
                "If you did not request this, you can safely ignore this email."
            ),
        )
        _log_audit(user.id, "PASSWORD_RESET_REQUEST", "User", user.id, f"Email: {user.email}")
        db.session.commit()

    return jsonify(
        {
            "message": "If an account exists for that email address, a password reset link has been sent."
        }
    ), 200


@api_auth_bp.post("/reset-password/<token>")
def api_reset_password(token):
    user = _verify_reset_token(token)
    if not user:
        return jsonify({"error": "This password reset link is invalid or has expired."}), 400
    if not user.is_active:
        return jsonify({"error": "Your account is deactivated. Please contact the administrator."}), 403

    data = request.get_json(silent=True) or request.form
    password = data.get("password") or ""
    confirm_password = data.get("confirm_password") or ""

    if len(password) < 6:
        return jsonify({"error": "Password must be at least 6 characters."}), 400
    if confirm_password and password != confirm_password:
        return jsonify({"error": "Passwords do not match."}), 400

    user.set_password(password)
    if not user.auth_provider:
        user.auth_provider = "local"
    _log_audit(user.id, "PASSWORD_RESET_COMPLETE", "User", user.id, f"Email: {user.email}")
    db.session.commit()

    return jsonify({"message": "Your password has been updated. You can now sign in."}), 200


@api_auth_bp.get("/profile")
def api_get_profile():
    user_id = session.get("user_id")
    if not user_id:
        return jsonify({"error": "Unauthorized"}), 401
    user = db.session.get(User, user_id)
    if not user:
        return jsonify({"error": "User not found"}), 404
    return jsonify({"user": _serialize_user(user)}), 200


@api_auth_bp.post("/profile")
def api_update_profile():
    user_id = session.get("user_id")
    if not user_id:
        return jsonify({"error": "Unauthorized"}), 401
    user = db.session.get(User, user_id)
    if not user:
        return jsonify({"error": "User not found"}), 404

    full_name = (request.form.get("full_name") or "").strip()
    phone = (request.form.get("phone") or "").strip()
    if not full_name or len(full_name) < 2:
        return jsonify({"error": "Full name must be at least 2 characters."}), 400

    file_storage = request.files.get("profile_photo")
    if file_storage and file_storage.filename:
        filename = secure_filename(file_storage.filename)
        if "." not in filename:
            return jsonify({"error": "Invalid image filename."}), 400
        ext = filename.rsplit(".", 1)[1].lower()
        if ext not in ALLOWED_PHOTO_EXTENSIONS:
            return jsonify({"error": "Only PNG, JPG, JPEG, and WEBP images are allowed."}), 400
        upload_dir = os.path.join(current_app.root_path, "static", "uploads", "avatars")
        os.makedirs(upload_dir, exist_ok=True)
        stored_name = f"{uuid.uuid4().hex}.{ext}"
        file_storage.save(os.path.join(upload_dir, stored_name))
        user.profile_photo = f"uploads/avatars/{stored_name}"

    user.full_name = full_name
    user.phone = phone or None

    _log_audit(user.id, "PROFILE_UPDATE", "User", user.id)
    db.session.commit()

    session["full_name"] = user.full_name
    role = (user.role or "customer").lower()
    session["approval_status"] = (
        "approved" if role == "customer" else (user.approval_status or "pending").lower()
    )

    return jsonify({"message": "Profile updated successfully.", "user": _serialize_user(user)}), 200


@api_auth_bp.post("/logout")
def api_logout():
    uid = session.get("user_id")
    if uid:
        _log_audit(uid, "LOGOUT", "User", uid)
        db.session.commit()
    session.clear()
    return jsonify({"message": "You have been logged out."}), 200