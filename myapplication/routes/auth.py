import json
import os
import re
import secrets
import uuid
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from flask import (
    Blueprint,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
from werkzeug.utils import secure_filename

from extensions import db
from models import AuditLog, Notification, User
from myapplication.routes import role_required
from myapplication.services.mailer import send_auto_email

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")

ALLOWED_PHOTO_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
RESET_TOKEN_SALT = "dreamhomes-password-reset"
RESET_TOKEN_MAX_AGE_SECONDS = 3600


def _redirect_by_role(role: str):
    role = (role or "customer").lower()
    if role in (
        "super_admin",
        "admin",
        "sales_manager",
        "sales_agent",
        "accounts_exec",
        "doc_exec",
        "site_coordinator",
    ):
        return redirect(url_for("admin.dashboard"))
    if role == "broker":
        return redirect(url_for("customer.broker_dashboard"))
    return redirect(url_for("customer.dashboard"))


def _save_avatar(file_storage):
    if not file_storage or not file_storage.filename:
        return None
    filename = secure_filename(file_storage.filename)
    if "." not in filename:
        raise ValueError("Invalid image filename.")
    ext = filename.rsplit(".", 1)[1].lower()
    if ext not in ALLOWED_PHOTO_EXTENSIONS:
        raise ValueError("Only PNG, JPG, JPEG, and WEBP images are allowed.")

    upload_dir = os.path.join(current_app.root_path, "static", "uploads", "avatars")
    os.makedirs(upload_dir, exist_ok=True)
    stored_name = f"{uuid.uuid4().hex}.{ext}"
    file_storage.save(os.path.join(upload_dir, stored_name))
    return f"uploads/avatars/{stored_name}"


def _log_audit(actor_id, action, entity_type, entity_id=None, details=None):
    db.session.add(
        AuditLog(
            actor_id=actor_id,
            action=action,
            entity_type=entity_type,
            entity_id=str(entity_id) if entity_id is not None else None,
            details=details,
        )
    )


def _start_session(user: User):
    role = (user.role or "customer").lower()
    status = "approved" if role == "customer" else (user.approval_status or "pending").lower()
    session.clear()
    session.permanent = True
    session["user_id"] = user.id
    session["full_name"] = user.full_name
    session["role"] = role
    session["approval_status"] = status


def _get_reset_serializer() -> URLSafeTimedSerializer:
    secret_key = current_app.config.get("SECRET_KEY")
    if not secret_key:
        raise RuntimeError("SECRET_KEY must be configured to generate password reset tokens.")
    return URLSafeTimedSerializer(secret_key)


def _generate_reset_token(user: User) -> str:
    serializer = _get_reset_serializer()
    payload = {"uid": user.id, "email": user.email.lower()}
    return serializer.dumps(payload, salt=RESET_TOKEN_SALT)


def _verify_reset_token(token: str):
    serializer = _get_reset_serializer()
    try:
        payload = serializer.loads(
            token,
            salt=RESET_TOKEN_SALT,
            max_age=RESET_TOKEN_MAX_AGE_SECONDS,
        )
    except (SignatureExpired, BadSignature):
        return None

    uid = payload.get("uid")
    email = (payload.get("email") or "").strip().lower()
    if not uid or not email:
        return None

    user = db.session.get(User, uid)
    if not user or (user.email or "").strip().lower() != email:
        return None
    return user


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if session.get("user_id"):
        return _redirect_by_role(session.get("role", "customer"))

    if request.method == "POST":
        email = (request.form.get("email") or "").strip().lower()
        password = request.form.get("password") or ""

        if not email or not EMAIL_RE.match(email) or not password:
            flash("Please enter a valid email address and password.", "danger")
            return render_template("auth/login.html")

        user = User.query.filter_by(email=email).first()
        if not user or not user.check_password(password):
            flash("Invalid email or password.", "danger")
            return render_template("auth/login.html")

        role = (user.role or "customer").lower()
        status = (user.approval_status or "pending").lower()
        if not user.is_active:
            flash("Your account is deactivated. Please contact the administrator.", "danger")
            return render_template("auth/login.html")
        if role != "customer" and status != "approved":
            flash(f"Your account is currently '{status}'. Please contact the administrator.", "warning")
            return render_template("auth/login.html")

        _start_session(user)
        _log_audit(user.id, "LOGIN_LOCAL", "User", user.id, f"Email: {user.email}")
        db.session.commit()

        flash(f"Welcome back, {user.full_name}!", "success")
        return _redirect_by_role(session["role"])

    return render_template("auth/login.html")


@auth_bp.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    if session.get("user_id"):
        return _redirect_by_role(session.get("role", "customer"))

    if request.method == "POST":
        email = (request.form.get("email") or "").strip().lower()
        if not email or not EMAIL_RE.match(email):
            flash("Please enter a valid email address.", "danger")
            return render_template("auth/forgot_password.html")

        user = User.query.filter_by(email=email).first()
        if user and user.is_active:
            token = _generate_reset_token(user)
            reset_url = url_for("auth.reset_password", token=token, _external=True)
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

        flash(
            "If an account exists for that email address, a password reset link has been sent.",
            "info",
        )
        return redirect(url_for("auth.login"))

    return render_template("auth/forgot_password.html")


@auth_bp.route("/reset-password/<token>", methods=["GET", "POST"])
def reset_password(token):
    if session.get("user_id"):
        return _redirect_by_role(session.get("role", "customer"))

    user = _verify_reset_token(token)
    if not user:
        flash("This password reset link is invalid or has expired.", "danger")
        return redirect(url_for("auth.forgot_password"))

    if not user.is_active:
        flash("Your account is deactivated. Please contact the administrator.", "danger")
        return redirect(url_for("auth.login"))

    if request.method == "POST":
        password = request.form.get("password") or ""
        confirm_password = request.form.get("confirm_password") or ""

        if len(password) < 6:
            flash("Password must be at least 6 characters.", "danger")
            return render_template("auth/reset_password.html", token=token)
        if confirm_password and password != confirm_password:
            flash("Passwords do not match.", "danger")
            return render_template("auth/reset_password.html", token=token)

        user.set_password(password)
        if not user.auth_provider:
            user.auth_provider = "local"
        _log_audit(user.id, "PASSWORD_RESET_COMPLETE", "User", user.id, f"Email: {user.email}")
        db.session.commit()

        flash("Your password has been updated. You can now sign in.", "success")
        return redirect(url_for("auth.login"))

    return render_template("auth/reset_password.html", token=token)


@auth_bp.route("/google")
def google_login():
    client_id = current_app.config.get("GOOGLE_CLIENT_ID")
    client_secret = current_app.config.get("GOOGLE_CLIENT_SECRET")
    redirect_uri = current_app.config.get("GOOGLE_REDIRECT_URI")

    if not client_id or not client_secret:
        flash(
            "Google OAuth is not configured yet. Add GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET in .env.",
            "warning",
        )
        return redirect(url_for("auth.login"))

    state = secrets.token_urlsafe(24)
    session["google_oauth_state"] = state
    if request.args.get("client") == "react":
        session["oauth_client"] = "react"

    params = urlencode(
        {
            "client_id": client_id,
            "redirect_uri": redirect_uri,
            "response_type": "code",
            "scope": "openid email profile",
            "state": state,
            "prompt": "select_account",
        }
    )
    return redirect(f"https://accounts.google.com/o/oauth2/v2/auth?{params}")


@auth_bp.route("/google/callback")
def google_callback():
    expected_state = session.pop("google_oauth_state", None)
    state = request.args.get("state")
    code = request.args.get("code")

    if not code or not expected_state or state != expected_state:
        flash("Google login verification failed. Please try again.", "danger")
        return redirect(url_for("auth.login"))

    token_payload = urlencode(
        {
            "code": code,
            "client_id": current_app.config.get("GOOGLE_CLIENT_ID"),
            "client_secret": current_app.config.get("GOOGLE_CLIENT_SECRET"),
            "redirect_uri": current_app.config.get("GOOGLE_REDIRECT_URI"),
            "grant_type": "authorization_code",
        }
    ).encode("utf-8")

    try:
        token_req = Request(
            "https://oauth2.googleapis.com/token",
            data=token_payload,
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
        with urlopen(token_req, timeout=15) as resp:
            token_data = json.loads(resp.read().decode("utf-8"))

        access_token = token_data.get("access_token")
        if not access_token:
            raise ValueError("Missing access token from Google.")

        info_req = Request(
            "https://openidconnect.googleapis.com/v1/userinfo",
            headers={"Authorization": f"Bearer {access_token}"},
        )
        with urlopen(info_req, timeout=15) as resp:
            userinfo = json.loads(resp.read().decode("utf-8"))
    except Exception:
        flash("Could not complete Google Mail sign-in. Check your OAuth credentials.", "danger")
        return redirect(url_for("auth.login"))

    email = (userinfo.get("email") or "").strip().lower()
    google_sub = userinfo.get("sub")
    full_name = (userinfo.get("name") or email.split("@")[0] or "Google User").strip()
    email_verified = bool(userinfo.get("email_verified", True))

    if not email or not email_verified:
        flash("Google account email is missing or unverified.", "danger")
        return redirect(url_for("auth.login"))

    user = None
    if google_sub:
        user = User.query.filter_by(google_sub=google_sub).first()
    if not user:
        user = User.query.filter_by(email=email).first()

    is_new_user = False
    if not user:
        is_new_user = True
        user = User(
            full_name=full_name,
            email=email,
            role="customer",
            approval_status="approved",
            auth_provider="google",
            google_sub=google_sub,
            is_active=True,
            password_hash=None,
        )
        db.session.add(user)
        db.session.flush()
    else:
        if google_sub and not user.google_sub:
            user.google_sub = google_sub
        if not user.auth_provider:
            user.auth_provider = "google"

    if not user.is_active:
        flash("Your account is deactivated. Please contact the administrator.", "danger")
        return redirect(url_for("auth.login"))

    role = (user.role or "customer").lower()
    if role != "customer" and (user.approval_status or "").lower() != "approved":
        db.session.commit()
        flash(
            f"Your account is currently '{user.approval_status}'. Please contact the administrator.",
            "warning",
        )
        return redirect(url_for("auth.login"))

    if is_new_user:
        db.session.add(
            Notification(
                user_id=user.id,
                title="Welcome to DreamHomes CRM",
                message="Your account was created using Google Mail. You can browse properties and request site visits.",
            )
        )
        send_auto_email(
            user.email,
            "Welcome to DreamHomes Real Estate CRM",
            f"Hi {user.full_name},\n\nYour Google Mail account is now active on DreamHomes CRM.",
        )

    _start_session(user)
    _log_audit(user.id, "LOGIN_GOOGLE", "User", user.id, f"Email: {user.email}")
    db.session.commit()

    if request.args.get("client") == "react" or session.pop("oauth_client", None) == "react":
        frontend_url = current_app.config.get("FRONTEND_URL", "http://localhost:5173").rstrip("/")
        return redirect(f"{frontend_url}/auth/callback")

    flash(f"Signed in with Google as {user.full_name}.", "success")
    return _redirect_by_role(session["role"])


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        full_name = (request.form.get("full_name") or "").strip()
        email = (request.form.get("email") or "").strip().lower()
        mobile = (request.form.get("mobile") or request.form.get("phone") or "").strip()
        role = (request.form.get("role") or "customer").strip().lower()
        password = request.form.get("password") or ""

        if role not in ("customer", "broker"):
            role = "customer"

        if not full_name or len(full_name) < 2:
            flash("Full name must be at least 2 characters.", "danger")
            return render_template("auth/register.html")
        if not email or not EMAIL_RE.match(email):
            flash("Please enter a valid email address.", "danger")
            return render_template("auth/register.html")
        if len(password) < 6:
            flash("Password must be at least 6 characters.", "danger")
            return render_template("auth/register.html")

        if User.query.filter_by(email=email).first():
            flash("An account with this email already exists.", "warning")
            return render_template("auth/register.html")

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
            flash("Registration complete! You can sign in now.", "success")
        else:
            send_auto_email(
                user.email,
                "DreamHomes CRM - Registration Received",
                f"Hi {user.full_name},\n\nYour {role} registration is pending administrator approval.",
            )
            flash("Registration submitted! Waiting for admin approval before login.", "info")
        db.session.commit()

        return redirect(url_for("auth.login"))

    return render_template("auth/register.html")


@auth_bp.route("/profile", methods=["GET", "POST"])
@role_required()
def profile():
    user = User.query.get_or_404(session["user_id"])

    if request.method == "POST":
        full_name = (request.form.get("full_name") or "").strip()
        phone = (request.form.get("phone") or "").strip()

        if not full_name or len(full_name) < 2:
            flash("Full name must be at least 2 characters.", "danger")
            return redirect(url_for("auth.profile"))

        try:
            new_photo = _save_avatar(request.files.get("profile_photo"))
        except ValueError as exc:
            flash(str(exc), "danger")
            return redirect(url_for("auth.profile"))

        user.full_name = full_name
        user.phone = phone or None
        if new_photo:
            user.profile_photo = new_photo

        _log_audit(user.id, "PROFILE_UPDATE", "User", user.id)
        db.session.commit()

        session["full_name"] = user.full_name
        role = (user.role or "customer").lower()
        session["approval_status"] = "approved" if role == "customer" else (user.approval_status or "pending").lower()
        flash("Profile updated successfully.", "success")
        return redirect(url_for("auth.profile"))

    return render_template("auth/profile.html", user=user, phone_value=user.phone or "")


@auth_bp.route("/logout")
def logout():
    uid = session.get("user_id")
    if uid:
        _log_audit(uid, "LOGOUT", "User", uid)
        db.session.commit()
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("property.home"))