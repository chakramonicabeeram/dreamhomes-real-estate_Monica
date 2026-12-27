import os
import uuid
from flask import Blueprint, current_app, jsonify, request, session
from sqlalchemy import func
from werkzeug.utils import secure_filename

from extensions import db
from models import (
    APPROVAL_CHOICES,
    AuditLog,
    Booking,
    EmailLog,
    Lead,
    Notification,
    Payment,
    Project,
    Property,
    ROLE_CHOICES,
    User,
)
from myapplication.routes import role_required
from myapplication.routes.admin import ROLE_METADATA
from myapplication.services.mailer import send_auto_email

api_admin_bp = Blueprint("api_admin", __name__, url_prefix="/api/admin")

ALLOWED_PHOTO_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}
STAFF_ROLES = (
    "super_admin",
    "admin",
    "sales_manager",
    "sales_agent",
    "accounts_exec",
    "doc_exec",
    "site_coordinator",
)


def _save_photo(file_storage):
    if not file_storage or not file_storage.filename:
        return None
    filename = secure_filename(file_storage.filename)
    if "." not in filename:
        raise ValueError("Invalid image filename.")
    ext = filename.rsplit(".", 1)[1].lower()
    if ext not in ALLOWED_PHOTO_EXTENSIONS:
        raise ValueError("Only PNG, JPG, JPEG, and WEBP images are allowed.")
    upload_dir = os.path.join(current_app.config["UPLOAD_FOLDER"], "avatars")
    os.makedirs(upload_dir, exist_ok=True)
    stored_name = f"{uuid.uuid4().hex}.{ext}"
    file_storage.save(os.path.join(upload_dir, stored_name))
    return f"uploads/avatars/{stored_name}"


def _user_dict(u: User):
    return {
        "id": u.id,
        "full_name": u.full_name,
        "email": u.email,
        "phone": u.phone or "",
        "role": (u.role or "customer").lower(),
        "approval_status": (u.approval_status or "pending").lower(),
        "is_active": bool(u.is_active),
        "auth_provider": u.auth_provider or "local",
        "profile_photo": u.profile_photo,
        "avatar_url": f"/static/{u.profile_photo.lstrip('/')}" if u.profile_photo else None,
    }


@api_admin_bp.get("/dashboard")
@role_required(*STAFF_ROLES)
def api_dashboard():
    stats = {
        "total_properties": Property.query.count(),
        "available": Property.query.filter_by(status="Available").count(),
        "reserved": Property.query.filter(
            Property.status.in_(("Reserved", "Booking Pending Approval"))
        ).count(),
        "sold": Property.query.filter_by(status="Sold").count(),
        "total_bookings": Booking.query.count(),
        "total_leads": Lead.query.count(),
    }
    recent_emails = [
        {
            "id": e.id,
            "recipient": getattr(e, "recipient", getattr(e, "to_email", "")),
            "subject": getattr(e, "subject", ""),
            "status": getattr(e, "status", "Sent"),
        }
        for e in EmailLog.query.order_by(EmailLog.id.desc()).limit(10).all()
    ]
    return jsonify(
        {
            "stats": stats,
            "users_count": User.query.count(),
            "projects_count": Project.query.count(),
            "recent_emails": recent_emails,
        }
    )


@api_admin_bp.get("/roles")
@role_required("super_admin", "admin")
def api_roles():
    counts = dict(db.session.query(User.role, func.count(User.id)).group_by(User.role).all())
    roles_data = []
    for key in ROLE_CHOICES:
        meta = ROLE_METADATA.get(key, {})
        roles_data.append(
            {
                "key": key,
                "title": meta.get("title", key.replace("_", " ").title()),
                "description": meta.get("description", ""),
                "permissions": meta.get("permissions", []),
                "user_count": counts.get(key, 0),
            }
        )
    return jsonify({"roles": roles_data, "role_choices": list(ROLE_CHOICES)})


@api_admin_bp.get("/users")
@role_required("super_admin", "admin")
def api_users():
    role_filter = (request.args.get("role") or "").strip().lower()
    status_filter = (request.args.get("status") or "").strip().lower()
    search = (request.args.get("q") or "").strip()

    query = User.query
    if role_filter in ROLE_CHOICES:
        query = query.filter(User.role == role_filter)
    if status_filter in APPROVAL_CHOICES:
        query = query.filter(User.approval_status == status_filter)
    if search:
        like = f"%{search}%"
        query = query.filter(
            db.or_(User.full_name.ilike(like), User.email.ilike(like), User.phone.ilike(like))
        )

    items = [_user_dict(u) for u in query.order_by(User.id.desc()).all()]
    return jsonify(
        {
            "users": items,
            "role_choices": list(ROLE_CHOICES),
            "approval_choices": list(APPROVAL_CHOICES),
        }
    )


@api_admin_bp.post("/users")
@role_required("super_admin", "admin")
def api_create_user():
    is_json = request.is_json
    data = request.get_json(silent=True) if is_json else request.form

    full_name = (data.get("full_name") or "").strip()
    email = (data.get("email") or "").strip().lower()
    phone = (data.get("phone") or "").strip()
    role = (data.get("role") or "customer").strip().lower()
    approval_status = (data.get("approval_status") or "approved").strip().lower()
    password = data.get("password") or ""

    if not full_name or not email:
        return jsonify({"error": "Full name and email are required."}), 400
    if role not in ROLE_CHOICES:
        role = "customer"
    if approval_status not in APPROVAL_CHOICES:
        approval_status = "pending"
    if User.query.filter_by(email=email).first():
        return jsonify({"error": "A user with that email already exists."}), 409

    photo_path = None
    if not is_json:
        try:
            photo_path = _save_photo(request.files.get("profile_photo"))
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400

    new_user = User(
        full_name=full_name,
        email=email,
        phone=phone or None,
        role=role,
        auth_provider="google" if not password else "local",
        approval_status=approval_status,
        is_active=approval_status != "rejected",
        profile_photo=photo_path,
    )
    if password:
        new_user.set_password(password)

    db.session.add(new_user)
    db.session.flush()
    db.session.add(
        AuditLog(
            actor_id=session.get("user_id"),
            action="CREATE_USER",
            entity_type="User",
            entity_id=new_user.id,
            details=f"Email: {email}, Role: {role}",
        )
    )
    db.session.commit()
    return jsonify({"message": f"User '{new_user.full_name}' created.", "user": _user_dict(new_user)}), 201


@api_admin_bp.get("/users/<int:user_id>")
@role_required("super_admin", "admin")
def api_get_user(user_id):
    user = User.query.get_or_404(user_id)
    return jsonify(
        {
            "user": _user_dict(user),
            "role_meta": ROLE_METADATA.get(user.role, {}),
            "approval_choices": list(APPROVAL_CHOICES),
        }
    )


@api_admin_bp.put("/users/<int:user_id>")
@role_required("super_admin", "admin")
def api_update_user(user_id):
    user = User.query.get_or_404(user_id)
    is_json = request.is_json
    data = request.get_json(silent=True) if is_json else request.form

    full_name = (data.get("full_name") or "").strip()
    email = (data.get("email") or "").strip().lower()
    phone = (data.get("phone") or "").strip()
    role = (data.get("role") or user.role).strip().lower()
    approval_status = (data.get("approval_status") or user.approval_status).strip().lower()
    password = data.get("password") or ""

    if not full_name or not email:
        return jsonify({"error": "Full name and email are required."}), 400
    if User.query.filter(User.email == email, User.id != user.id).first():
        return jsonify({"error": "Another user already uses that email."}), 409

    if not is_json:
        try:
            new_photo = _save_photo(request.files.get("profile_photo"))
            if new_photo:
                user.profile_photo = new_photo
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400

    user.full_name = full_name
    user.email = email
    user.phone = phone or None
    if role in ROLE_CHOICES:
        user.role = role
    if approval_status in APPROVAL_CHOICES:
        user.approval_status = approval_status
        user.is_active = approval_status != "rejected"
    if password.strip():
        user.set_password(password)

    db.session.add(
        AuditLog(
            actor_id=session.get("user_id"),
            action="UPDATE_USER",
            entity_type="User",
            entity_id=user.id,
            details=f"Role: {user.role}, Status: {user.approval_status}",
        )
    )
    db.session.commit()
    return jsonify({"message": f"Updated '{user.full_name}'.", "user": _user_dict(user)})


@api_admin_bp.post("/users/<int:user_id>/status/<string:status>")
@role_required("super_admin", "admin")
def api_set_user_status(user_id, status):
    user = User.query.get_or_404(user_id)
    status = status.strip().lower()
    if status not in APPROVAL_CHOICES:
        return jsonify({"error": "Invalid status action."}), 400

    user.approval_status = status
    user.is_active = status != "rejected"
    db.session.add(
        Notification(
            user_id=user.id,
            title="Account Status Updated",
            message=f"Your account approval status is now '{status}'.",
        )
    )
    if user.email:
        send_auto_email(
            user.email,
            "DreamHomes CRM - Account Status Update",
            f"Hi {user.full_name},\n\nYour account status is now '{status}'.",
        )
    db.session.commit()
    return jsonify({"message": f"{user.full_name} status updated to '{status}'.", "user": _user_dict(user)})


@api_admin_bp.get("/projects")
@role_required("super_admin", "admin", "sales_manager")
def api_projects():
    q = (request.args.get("q") or "").strip()
    status_filter = (request.args.get("status") or "").strip()
    pq = Project.query
    if q:
        like = f"%{q}%"
        pq = pq.filter(
            db.or_(
                Project.project_name.ilike(like),
                Project.project_code.ilike(like),
                Project.city.ilike(like),
            )
        )
    if status_filter:
        pq = pq.filter(Project.project_status == status_filter)

    items = [
        {
            "id": p.id,
            "project_code": p.project_code,
            "project_name": p.project_name,
            "project_type": p.project_type,
            "location": p.location,
            "city": p.city,
            "total_area": p.total_area,
            "area_unit": p.area_unit,
            "project_status": p.project_status,
            "description": p.description or "",
        }
        for p in pq.order_by(Project.id.desc()).all()
    ]
    return jsonify({"projects": items})


@api_admin_bp.post("/projects")
@role_required("super_admin", "admin", "sales_manager")
def api_create_project():
    data = request.get_json(silent=True) or request.form
    project_code = (data.get("project_code") or "").strip().upper()
    project_name = (data.get("project_name") or "").strip()
    project_type = (data.get("project_type") or "Township").strip()
    location = (data.get("location") or "").strip()
    city = (data.get("city") or "").strip()
    area_raw = str(data.get("total_area") or "").strip()
    area_unit = (data.get("area_unit") or "Acres").strip()
    description = (data.get("description") or "").strip()

    if not project_code or not project_name or not location or not city:
        return jsonify({"error": "Project code, name, location, and city are required."}), 400
    if Project.query.filter_by(project_code=project_code).first():
        return jsonify({"error": "Project code already exists."}), 409

    try:
        total_area = float(area_raw) if area_raw else 0.0
        if total_area < 0:
            raise ValueError()
    except ValueError:
        return jsonify({"error": "Please enter a valid total area."}), 400

    new_project = Project(
        project_code=project_code,
        project_name=project_name,
        project_type=project_type,
        location=location,
        city=city,
        total_area=total_area,
        area_unit=area_unit,
        project_status="Active",
        description=description or None,
    )
    db.session.add(new_project)
    db.session.commit()
    return jsonify({"message": f"Project '{project_name}' created.", "id": new_project.id}), 201


@api_admin_bp.get("/bookings")
@role_required("super_admin", "admin", "sales_manager", "accounts_exec")
def api_bookings():
    status_filter = (request.args.get("status") or "").strip()
    bq = Booking.query
    if status_filter:
        bq = bq.filter(Booking.status == status_filter)
    items = []
    for b in bq.order_by(Booking.id.desc()).all():
        paid = sum(float(p.amount or 0) for p in (b.payments or []))
        items.append(
            {
                "id": b.id,
                "booking_code": b.booking_code,
                "status": b.status,
                "customer_name": b.customer.full_name if b.customer else "",
                "customer_email": b.customer.email if b.customer else "",
                "property_title": b.property.title if b.property else "",
                "total_paid": paid,
            }
        )
    return jsonify({"bookings": items})


@api_admin_bp.post("/bookings/<int:booking_id>/status")
@role_required("super_admin", "admin", "sales_manager")
def api_update_booking_status(booking_id):
    booking = Booking.query.get_or_404(booking_id)
    data = request.get_json(silent=True) or request.form
    new_status = (data.get("status") or "").strip()
    if new_status not in ("Confirmed", "Booked", "Rejected", "Cancelled"):
        return jsonify({"error": "Invalid booking status."}), 400

    booking.status = new_status
    prop = booking.property
    if prop:
        if new_status in ("Confirmed", "Booked"):
            prop.status = "Booked"
        elif new_status in ("Rejected", "Cancelled"):
            prop.status = "Available"

    customer = booking.customer
    if customer:
        db.session.add(
            Notification(
                user_id=customer.id,
                title=f"Booking {new_status}",
                message=f"Booking {booking.booking_code} is now {new_status}.",
            )
        )
        if customer.email:
            send_auto_email(
                customer.email,
                f"DreamHomes CRM - Booking {booking.booking_code} {new_status}",
                f"Hi {customer.full_name},\n\nYour booking {booking.booking_code} status is now: {new_status}.",
            )

    db.session.add(
        AuditLog(
            actor_id=session.get("user_id"),
            action="BOOKING_STATUS",
            entity_type="Booking",
            entity_id=booking.id,
            details=new_status,
        )
    )
    db.session.commit()
    return jsonify({"message": f"Booking {booking.booking_code} marked as {new_status}."})


@api_admin_bp.post("/bookings/<int:booking_id>/payments")
@role_required("super_admin", "admin", "accounts_exec")
def api_record_payment(booking_id):
    booking = Booking.query.get_or_404(booking_id)
    data = request.get_json(silent=True) or request.form
    amount_raw = str(data.get("amount") or "").strip()
    mode = (data.get("payment_mode") or "UPI").strip()
    ref_no = (data.get("reference_no") or "").strip()

    try:
        amount = float(amount_raw)
        if amount <= 0:
            raise ValueError()
    except ValueError:
        return jsonify({"error": "Please enter a valid payment amount greater than zero."}), 400

    payment = Payment(
        booking_id=booking.id,
        amount=amount,
        payment_mode=mode,
        reference_no=ref_no or None,
        status="Paid",
        recorded_by_id=session.get("user_id"),
    )
    db.session.add(payment)

    customer = booking.customer
    if customer and customer.email:
        send_auto_email(
            customer.email,
            f"DreamHomes CRM - Payment Receipt ({booking.booking_code})",
            f"Hi {customer.full_name},\n\nWe recorded a payment of {amount:.2f} via {mode} for booking {booking.booking_code}.",
        )

    db.session.commit()
    return jsonify({"message": f"Payment of {amount:.2f} recorded for {booking.booking_code}."}), 201