
from datetime import datetime
from functools import wraps

from flask import Blueprint, current_app, jsonify, request, session

from extensions import db
from models import (
    ACTIVE_BOOKING_STATUSES,
    Booking,
    Notification,
    Project,
    Property,
    SiteVisit,
    User,
)
from myapplication.services.mailer import send_auto_email
from myapplication.routes.auth import (
    _log_audit,
    _start_session,
    _generate_reset_token,
    _verify_reset_token,
    EMAIL_RE,
)

api_bp = Blueprint("api", __name__, url_prefix="/api")

ADMIN_ROLES = {
    "super_admin",
    "admin",
    "sales_manager",
    "sales_agent",
    "accounts_exec",
    "doc_exec",
    "site_coordinator",
}


def error(message, status=400):
    return jsonify({"success": False, "message": message}), status


def current_user():
    user_id = session.get("user_id")
    return User.query.get(user_id) if user_id else None


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        user = current_user()

        if not user:
            return error("Please sign in to continue.", 401)

        role = (user.role or "customer").lower()
        approval = (user.approval_status or "approved").lower()

        if role == "broker" and approval != "approved":
            return error(
                "Your account is awaiting administrator approval.",
                403,
            )

        if not user.is_active:
            return error("Your account is inactive.", 403)

        return view(*args, **kwargs)

    return wrapped


def roles_required(*roles):
    allowed = {role.lower() for role in roles}

    def decorator(view):
        @wraps(view)
        @login_required
        def wrapped(*args, **kwargs):
            user = current_user()

            if (user.role or "").lower() not in allowed:
                return error(
                    "You are not authorized to access this resource.",
                    403,
                )

            return view(*args, **kwargs)

        return wrapped

    return decorator


def property_data(prop):
    project = prop.project
    images = prop.images.all()

    return {
        "id": prop.id,
        "property_code": prop.property_code,
        "title": prop.title,
        "property_type": prop.property_type,
        "phase": prop.phase,
        "sector": prop.sector,
        "facing": prop.facing,
        "location": prop.location,
        "city": prop.city,
        "area_sqft": prop.area_sqft,
        "price": prop.price,
        "status": prop.status,
        "image_url": prop.image_url,
        "description": prop.description,
        "project": {
            "id": project.id,
            "name": project.project_name,
            "location": project.location,
            "city": project.city,
        } if project else None,
        "images": [
            {
                "id": image.id,
                "image_url": image.image_url,
                "caption": image.caption,
            }
            for image in images
        ],
    }


def user_data(user):
    return {
        "id": user.id,
        "full_name": user.full_name,
        "email": user.email,
        "phone": user.phone,
        "role": user.role,
        "approval_status": user.approval_status,
        "is_active": user.is_active,
    }


def booking_data(booking):
    prop = booking.property

    return {
        "id": booking.id,
        "booking_code": booking.booking_code,
        "booking_amount": booking.booking_amount,
        "status": booking.status,
        "notes": booking.notes,
        "created_at": (
            booking.created_at.isoformat()
            if booking.created_at else None
        ),
        "property": {
            "id": prop.id,
            "title": prop.title,
            "property_code": prop.property_code,
            "city": prop.city,
            "price": prop.price,
            "image_url": prop.image_url,
        } if prop else None,
    }


def visit_data(visit):
    prop = visit.property

    return {
        "id": visit.id,
        "visit_date": (
            visit.visit_date.isoformat()
            if visit.visit_date else None
        ),
        "status": visit.status,
        "notes": visit.notes,
        "property": {
            "id": prop.id,
            "title": prop.title,
            "city": prop.city,
            "image_url": prop.image_url,
        } if prop else None,
    }


# ---------------- AUTHENTICATION ----------------

@api_bp.post("/auth/login")
def api_login():
    data = request.get_json(silent=True) or {}

    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    if not email or not EMAIL_RE.match(email):
        return error("Please enter a valid email address.")

    if not password:
        return error("Password is required.")

    user = User.query.filter_by(email=email).first()

    if not user or not user.check_password(password):
        return error("Incorrect email or password.", 401)

    if not user.is_active:
        return error(
            "Your account is inactive. Please contact the administrator.",
            403,
        )

    role = (user.role or "customer").lower()
    approval = (user.approval_status or "approved").lower()

    if role == "broker" and approval != "approved":
        return error(
            "Your account is awaiting administrator approval.",
            403,
        )

    if role not in ("customer", "broker") and role not in ADMIN_ROLES:
        return error("Your account role is not authorized.", 403)

    if role in ("customer", "broker") and approval != "approved":
        return error(
            "Your account is awaiting administrator approval.",
            403,
        )

    _start_session(user)

    _log_audit(
        user.id,
        "LOGIN_LOCAL",
        "User",
        user.id,
        "React API login",
    )

    db.session.commit()

    return jsonify({
        "success": True,
        "message": "Login successful.",
        "user": user_data(user),
    })


@api_bp.post("/auth/register")
def api_register():
    data = request.get_json(silent=True) or {}

    full_name = (data.get("full_name") or "").strip()
    email = (data.get("email") or "").strip().lower()
    phone = (data.get("phone") or data.get("mobile") or "").strip()
    role = (data.get("role") or "customer").strip().lower()
    password = data.get("password") or ""

    if role not in ("customer", "broker"):
        role = "customer"

    if len(full_name) < 2:
        return error("Full name must be at least 2 characters.")

    if not EMAIL_RE.match(email):
        return error("Please enter a valid email address.")

    if len(password) < 6:
        return error("Password must be at least 6 characters.")

    if User.query.filter_by(email=email).first():
        return error("An account with this email already exists.", 409)

    approval_status = "approved" if role == "customer" else "pending"

    user = User(
        full_name=full_name,
        email=email,
        phone=phone or None,
        role=role,
        auth_provider="local",
        approval_status=approval_status,
        is_active=True,
    )

    user.set_password(password)
    db.session.add(user)
    db.session.flush()

    _log_audit(
        user.id,
        "REGISTER",
        "User",
        user.id,
        f"Role: {role}",
    )

    if approval_status == "approved":
        send_auto_email(
            user.email,
            "DreamHomes CRM - Account Active",
            (
                f"Hi {user.full_name},\n\n"
                f"Your {role} account is active. You can sign in now."
            ),
        )
        message = "Registration complete! You can sign in now."
    else:
        send_auto_email(
            user.email,
            "DreamHomes CRM - Registration Received",
            (
                f"Hi {user.full_name},\n\n"
                "Your broker registration is pending administrator approval."
            ),
        )
        message = "Registration submitted! Waiting for admin approval."

    db.session.commit()

    return jsonify({
        "success": True,
        "message": message,
        "approval_status": approval_status,
    }), 201


@api_bp.get("/auth/me")
@login_required
def api_me():
    return jsonify({
        "success": True,
        "user": user_data(current_user()),
    })


@api_bp.post("/auth/logout")
def api_logout():
    session.clear()

    return jsonify({
        "success": True,
        "message": "Logged out successfully.",
    })


@api_bp.post("/auth/forgot-password")
def api_forgot_password():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()

    if not email or not EMAIL_RE.match(email):
        return error("Please enter a valid email address.")

    user = User.query.filter_by(email=email).first()

    # Always return the same response to avoid revealing registered emails.
    response = {
        "success": True,
        "message": (
            "If an account exists with that email, "
            "a password reset link has been sent."
        ),
    }

    if not user or not user.is_active:
        return jsonify(response)

    token = _generate_reset_token(user)

    frontend_url = (
        current_app.config.get("FRONTEND_URL")
        or "http://localhost:5173"
    ).rstrip("/")

    reset_url = f"{frontend_url}/reset-password/{token}"

    email_body = (
        f"Hi {user.full_name},\n\n"
        "We received a request to reset your DreamHomes CRM password.\n\n"
        f"Use this link to choose a new password:\n{reset_url}\n\n"
        "This link expires in one hour. If you did not request this, "
        "you can ignore this email.\n\n"
        "DreamHomes Real Estate"
    )

    send_auto_email(
        user.email,
        "DreamHomes CRM - Password Reset",
        email_body,
    )

    return jsonify(response)


@api_bp.post("/auth/reset-password")
def api_reset_password():
    data = request.get_json(silent=True) or {}

    token = (data.get("token") or "").strip()
    password = data.get("password") or ""
    confirm_password = data.get("confirm_password") or ""

    if not token:
        return error("Password reset token is required.")

    if len(password) < 6:
        return error("Password must be at least 6 characters.")

    if password != confirm_password:
        return error("Passwords do not match.")

    user = _verify_reset_token(token)

    if not user:
        return error(
            "This password reset link is invalid or has expired.",
            400,
        )

    if not user.is_active:
        return error("This account is inactive.", 403)

    user.set_password(password)

    _log_audit(
        user.id,
        "PASSWORD_RESET",
        "User",
        user.id,
        "Password reset through React frontend",
    )

    db.session.commit()

    send_auto_email(
        user.email,
        "DreamHomes CRM - Password Changed",
        (
            f"Hi {user.full_name},\n\n"
            "Your DreamHomes CRM password has been changed successfully. "
            "If you did not make this change, please contact support."
        ),
    )

    return jsonify({
        "success": True,
        "message": "Your password has been reset. You can now sign in.",
    })


# ---------------- PROPERTIES ----------------

@api_bp.get("/properties")
def api_properties():
    query = Property.query

    search = (request.args.get("q") or "").strip()
    prop_type = (request.args.get("type") or "").strip()
    status = (request.args.get("status") or "").strip()
    city = (request.args.get("city") or "").strip()

    if search:
        like = f"%{search}%"
        query = query.filter(
            Property.title.ilike(like)
            | Property.location.ilike(like)
            | Property.city.ilike(like)
            | Property.property_code.ilike(like)
        )

    if prop_type:
        query = query.filter(Property.property_type == prop_type)

    if status:
        query = query.filter(Property.status == status)

    if city:
        query = query.filter(Property.city.ilike(f"%{city}%"))

    properties = query.order_by(Property.id.desc()).all()

    return jsonify({
        "success": True,
        "properties": [property_data(prop) for prop in properties],
    })


@api_bp.get("/properties/<int:property_id>")
def api_property_detail(property_id):
    prop = Property.query.get(property_id)

    if not prop:
        return error("Property not found.", 404)

    return jsonify({
        "success": True,
        "property": property_data(prop),
    })


@api_bp.get("/projects")
def api_projects():
    projects = Project.query.order_by(
        Project.project_name.asc()
    ).all()

    return jsonify({
        "success": True,
        "projects": [
            {
                "id": project.id,
                "project_code": project.project_code,
                "project_name": project.project_name,
                "project_type": project.project_type,
                "location": project.location,
                "city": project.city,
                "project_status": project.project_status,
            }
            for project in projects
        ],
    })


# ---------------- CUSTOMER DASHBOARD ----------------

@api_bp.get("/customer/dashboard")
@roles_required("customer", "admin", "super_admin")
def api_customer_dashboard():
    user = current_user()

    bookings = (
        Booking.query.filter_by(customer_id=user.id)
        .order_by(Booking.id.desc())
        .all()
    )

    visits = (
        SiteVisit.query.filter_by(customer_id=user.id)
        .order_by(SiteVisit.id.desc())
        .all()
    )

    notifications = (
        Notification.query.filter_by(user_id=user.id)
        .order_by(Notification.id.desc())
        .limit(15)
        .all()
    )

    return jsonify({
        "success": True,
        "user": user_data(user),
        "bookings": [booking_data(item) for item in bookings],
        "visits": [visit_data(item) for item in visits],
        "notifications": [
            {
                "id": item.id,
                "title": item.title,
                "message": item.message,
                "is_read": item.is_read,
                "created_at": (
                    item.created_at.isoformat()
                    if item.created_at else None
                ),
            }
            for item in notifications
        ],
    })


# ---------------- BROKER DASHBOARD ----------------

@api_bp.get("/broker/dashboard")
@roles_required("broker", "admin", "super_admin")
def api_broker_dashboard():
    user = current_user()

    bookings = (
        Booking.query.filter_by(broker_id=user.id)
        .order_by(Booking.id.desc())
        .all()
    )

    return jsonify({
        "success": True,
        "user": user_data(user),
        "bookings": [booking_data(item) for item in bookings],
    })


# ---------------- BOOKING AND SITE VISITS ----------------

@api_bp.post("/customer/book/<int:property_id>")
@roles_required("customer", "broker", "admin", "super_admin")
def api_create_booking(property_id):
    data = request.get_json(silent=True) or {}

    prop = Property.query.get(property_id)

    if not prop:
        return error("Property not found.", 404)

    if prop.status != "Available":
        return error(
            "This property is not available for booking.",
            409,
        )

    existing = Booking.query.filter(
        Booking.property_id == prop.id,
        Booking.status.in_(ACTIVE_BOOKING_STATUSES),
    ).first()

    if existing:
        return error(
            "An active booking already exists for this property.",
            409,
        )

    user = current_user()

    try:
        amount = float(data.get("booking_amount") or prop.price or 0)
        if amount <= 0:
            raise ValueError
    except (ValueError, TypeError):
        return error("Booking amount must be greater than zero.")

    booking = Booking(
        booking_code=(
            f"DH-BK-{int(datetime.utcnow().timestamp())}-{prop.id}"
        ),
        property_id=prop.id,
        customer_id=user.id,
        broker_id=(
            user.id if (user.role or "").lower() == "broker" else None
        ),
        booking_amount=amount,
        status="Pending Approval",
        notes=(data.get("notes") or "").strip() or None,
    )

    prop.status = "Booking Pending Approval"

    db.session.add(booking)
    db.session.flush()

    for staff in User.query.filter(
        User.role.in_(("super_admin", "admin", "sales_manager"))
    ).all():
        db.session.add(Notification(
            user_id=staff.id,
            title="New Booking Request",
            message=(
                f"Booking {booking.booking_code} "
                f"submitted for {prop.title}."
            ),
        ))

    if user.email:
        send_auto_email(
            user.email,
            f"DreamHomes CRM - Booking Request {booking.booking_code}",
            (
                f"Hi {user.full_name},\n\n"
                f"Your booking request for {prop.title} is pending approval."
            ),
        )

    _log_audit(
        user.id,
        "CREATE_BOOKING",
        "Booking",
        booking.id,
        f"Code: {booking.booking_code}, Property: {prop.id}",
    )

    db.session.commit()

    return jsonify({
        "success": True,
        "message": "Booking request submitted successfully.",
        "booking": booking_data(booking),
    }), 201


@api_bp.post("/customer/visit/<int:property_id>")
@login_required
def api_schedule_visit(property_id):
    data = request.get_json(silent=True) or {}

    prop = Property.query.get(property_id)

    if not prop:
        return error("Property not found.", 404)

    user = current_user()

    visitor_name = (
        data.get("visitor_name") or user.full_name or ""
    ).strip()

    visitor_phone = (
        data.get("visitor_phone") or user.phone or ""
    ).strip()

    date_value = (data.get("visit_date") or "").strip()
    notes = (data.get("notes") or "").strip()

    if not visitor_name or not visitor_phone:
        return error("Visitor name and phone number are required.")

    try:
        visit_date = datetime.fromisoformat(
            date_value.replace("Z", "+00:00")
        )
    except (ValueError, TypeError):
        return error("Please choose a valid site visit date.")

    visit = SiteVisit(
        property_id=prop.id,
        customer_id=user.id,
        visit_date=visit_date,
        status="Scheduled",
        notes=f"{visitor_name} ({visitor_phone}) - {notes}".strip(" -"),
    )

    db.session.add(visit)

    if user.email:
        send_auto_email(
            user.email,
            f"DreamHomes CRM - Site Visit Scheduled ({prop.title})",
            (
                f"Hi {user.full_name},\n\n"
                f"Your site visit for {prop.title} is scheduled for "
                f"{visit_date.strftime('%Y-%m-%d %H:%M')}."
            ),
        )

    db.session.commit()

    return jsonify({
        "success": True,
        "message": "Site visit scheduled successfully.",
        "visit": visit_data(visit),
    }), 201


# ---------------- ADMIN USERS ----------------

@api_bp.get("/admin/users")
@roles_required("super_admin", "admin")
def api_admin_users():
    query = User.query

    role = (request.args.get("role") or "").strip()
    search = (request.args.get("q") or "").strip()

    if role:
        query = query.filter(User.role == role)

    if search:
        like = f"%{search}%"
        query = query.filter(
            User.full_name.ilike(like)
            | User.email.ilike(like)
        )

    users = query.order_by(User.id.desc()).all()

    return jsonify({
        "success": True,
        "users": [user_data(user) for user in users],
    })
