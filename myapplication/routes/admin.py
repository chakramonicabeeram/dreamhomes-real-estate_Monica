import os
import uuid
from flask import Blueprint, current_app, flash, redirect, render_template, request, session, url_for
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
from myapplication.services.mailer import send_auto_email

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")

ALLOWED_PHOTO_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}

ROLE_METADATA = {
    "super_admin": {
        "title": "Super Administrator",
        "description": "Global system configuration, audit logs, users, roles, and exports.",
        "permissions": ["Global Config", "Audit Logs", "Users CRUD", "All Modules"],
    },
    "admin": {
        "title": "Company Administrator",
        "description": "Full platform control: manage users, approve/hold/reject roles, manage projects and properties.",
        "permissions": ["Users CRUD", "Role Approvals", "Projects & Units", "Bookings & Payments"],
    },
    "sales_manager": {
        "title": "Sales Manager",
        "description": "Oversees township projects, property inventory, sales agents, and bookings.",
        "permissions": ["Dashboard", "Projects", "Inventory", "Bookings"],
    },
    "sales_agent": {
        "title": "Sales Agent",
        "description": "Handles buyer leads, site visits, and unit reservations.",
        "permissions": ["Dashboard", "Leads", "Inventory"],
    },
    "accounts_exec": {
        "title": "Accounts Executive",
        "description": "Records payments, tracks balances, and reviews financial logs.",
        "permissions": ["Bookings", "Payments", "Reports"],
    },
    "doc_exec": {
        "title": "Documentation Executive",
        "description": "Manages property records, agreements, and handover status.",
        "permissions": ["Inventory", "Documents"],
    },
    "site_coordinator": {
        "title": "Site Coordinator",
        "description": "Coordinates site visits and property availability updates.",
        "permissions": ["Site Visits", "Inventory"],
    },
    "broker": {
        "title": "Broker / Channel Partner",
        "description": "Refers buyers, tracks referred bookings, and coordinates site visits.",
        "permissions": ["Catalog", "Referrals", "Bookings"],
    },
    "customer": {
        "title": "Customer / Buyer",
        "description": "Browses properties, submits enquiries, books units, and manages profile.",
        "permissions": ["Catalog", "Bookings", "Profile"],
    },
}


def _save_profile_photo(file_storage):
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


@admin_bp.route("/dashboard")
@role_required("super_admin", "admin", "sales_manager", "sales_agent", "accounts_exec", "doc_exec", "site_coordinator")
def dashboard():
    stats = {
        "total_properties": Property.query.count(),
        "available": Property.query.filter_by(status="Available").count(),
        "reserved": Property.query.filter(Property.status.in_(("Reserved", "Booking Pending Approval"))).count(),
        "sold": Property.query.filter_by(status="Sold").count(),
        "total_bookings": Booking.query.count(),
        "total_leads": Lead.query.count(),
    }
    recent_emails = EmailLog.query.order_by(EmailLog.id.desc()).limit(10).all()
    return render_template(
        "admin/dashboard.html",
        stats=stats,
        users_count=User.query.count(),
        projects_count=Project.query.count(),
        recent_emails=recent_emails,
    )


@admin_bp.route("/users")
@role_required("super_admin", "admin")
def users():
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

    all_users = query.order_by(User.id.desc()).all()
    return render_template(
        "admin/users.html",
        users=all_users,
        role_choices=ROLE_CHOICES,
        approval_choices=APPROVAL_CHOICES,
        role_filter=role_filter,
        status_filter=status_filter,
        search=search,
    )


@admin_bp.route("/users/new", methods=["GET", "POST"])
@role_required("super_admin", "admin")
def add_user():
    if request.method == "POST":
        full_name = (request.form.get("full_name") or "").strip()
        email = (request.form.get("email") or "").strip().lower()
        phone = (request.form.get("phone") or "").strip()
        role = (request.form.get("role") or "customer").strip().lower()
        approval_status = (request.form.get("approval_status") or "approved").strip().lower()
        password = request.form.get("password") or ""

        if not full_name or not email:
            flash("Full name and email are required.", "danger")
            return render_template(
                "admin/user_form.html",
                mode="create",
                user=None,
                phone_value=phone,
                role_choices=ROLE_CHOICES,
                approval_choices=APPROVAL_CHOICES,
            )

        if role not in ROLE_CHOICES:
            role = "customer"
        if approval_status not in APPROVAL_CHOICES:
            approval_status = "pending"

        if User.query.filter_by(email=email).first():
            flash("A user with that email already exists.", "warning")
            return render_template(
                "admin/user_form.html",
                mode="create",
                user=None,
                phone_value=phone,
                role_choices=ROLE_CHOICES,
                approval_choices=APPROVAL_CHOICES,
            )

        try:
            photo_path = _save_profile_photo(request.files.get("profile_photo"))
        except ValueError as exc:
            flash(str(exc), "danger")
            return render_template(
                "admin/user_form.html",
                mode="create",
                user=None,
                phone_value=phone,
                role_choices=ROLE_CHOICES,
                approval_choices=APPROVAL_CHOICES,
            )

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
        flash(f"User '{new_user.full_name}' created.", "success")
        return redirect(url_for("admin.view_user", user_id=new_user.id))

    return render_template(
        "admin/user_form.html",
        mode="create",
        user=None,
        phone_value="",
        role_choices=ROLE_CHOICES,
        approval_choices=APPROVAL_CHOICES,
    )


@admin_bp.route("/users/<int:user_id>")
@role_required("super_admin", "admin")
def view_user(user_id):
    user = User.query.get_or_404(user_id)
    return render_template(
        "admin/user_detail.html",
        user=user,
        phone_value=user.phone or "",
        role_meta=ROLE_METADATA.get(user.role, {}),
        approval_choices=APPROVAL_CHOICES,
    )


@admin_bp.route("/users/<int:user_id>/edit", methods=["GET", "POST"])
@role_required("super_admin", "admin")
def edit_user(user_id):
    user = User.query.get_or_404(user_id)

    if request.method == "POST":
        full_name = (request.form.get("full_name") or "").strip()
        email = (request.form.get("email") or "").strip().lower()
        phone = (request.form.get("phone") or "").strip()
        role = (request.form.get("role") or user.role).strip().lower()
        approval_status = (request.form.get("approval_status") or user.approval_status).strip().lower()
        password = request.form.get("password") or ""

        if not full_name or not email:
            flash("Full name and email are required.", "danger")
            return render_template(
                "admin/user_form.html",
                mode="edit",
                user=user,
                phone_value=phone,
                role_choices=ROLE_CHOICES,
                approval_choices=APPROVAL_CHOICES,
            )

        duplicate = User.query.filter(User.email == email, User.id != user.id).first()
        if duplicate:
            flash("Another user already uses that email.", "warning")
            return render_template(
                "admin/user_form.html",
                mode="edit",
                user=user,
                phone_value=phone,
                role_choices=ROLE_CHOICES,
                approval_choices=APPROVAL_CHOICES,
            )

        try:
            new_photo = _save_profile_photo(request.files.get("profile_photo"))
        except ValueError as exc:
            flash(str(exc), "danger")
            return render_template(
                "admin/user_form.html",
                mode="edit",
                user=user,
                phone_value=phone,
                role_choices=ROLE_CHOICES,
                approval_choices=APPROVAL_CHOICES,
            )

        user.full_name = full_name
        user.email = email
        user.phone = phone or None
        if role in ROLE_CHOICES:
            user.role = role
        if approval_status in APPROVAL_CHOICES:
            user.approval_status = approval_status
            user.is_active = approval_status != "rejected"
        if new_photo:
            user.profile_photo = new_photo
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
        flash(f"Updated '{user.full_name}'.", "success")
        return redirect(url_for("admin.view_user", user_id=user.id))

    return render_template(
        "admin/user_form.html",
        mode="edit",
        user=user,
        phone_value=user.phone or "",
        role_choices=ROLE_CHOICES,
        approval_choices=APPROVAL_CHOICES,
    )


@admin_bp.route("/users/<int:user_id>/status/<string:status>", methods=["POST"])
@role_required("super_admin", "admin")
def set_user_status(user_id, status):
    user = User.query.get_or_404(user_id)
    status = status.strip().lower()
    if status not in APPROVAL_CHOICES:
        flash("Invalid status action.", "danger")
        return redirect(url_for("admin.users"))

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
    flash(f"{user.full_name} status updated to '{status}'.", "info")
    return redirect(request.referrer or url_for("admin.users"))


@admin_bp.route("/roles")
@role_required("super_admin", "admin")
def roles():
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
    return render_template("admin/roles.html", roles=roles_data)


@admin_bp.route("/projects", methods=["GET", "POST"])
@role_required("super_admin", "admin", "sales_manager")
def projects():
    if request.method == "POST":
        project_code = (request.form.get("project_code") or "").strip().upper()
        project_name = (request.form.get("project_name") or "").strip()
        project_type = (request.form.get("project_type") or "Township").strip()
        location = (request.form.get("location") or "").strip()
        city = (request.form.get("city") or "").strip()
        area_raw = (request.form.get("total_area") or "").strip()
        area_unit = (request.form.get("area_unit") or "Acres").strip()
        description = (request.form.get("description") or "").strip()

        if not project_code or not project_name or not location or not city:
            flash("Project code, name, location, and city are required.", "danger")
        elif Project.query.filter_by(project_code=project_code).first():
            flash("Project code already exists.", "warning")
        else:
            try:
                total_area = float(area_raw) if area_raw else 0.0
                if total_area < 0:
                    raise ValueError("Area cannot be negative.")
            except ValueError:
                flash("Please enter a valid total area.", "danger")
                all_projects = Project.query.order_by(Project.id.desc()).all()
                return render_template("admin/projects.html", projects=all_projects)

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
            flash(f"Project '{project_name}' created.", "success")
            return redirect(url_for("admin.projects"))

    q = (request.args.get("q") or "").strip()
    status_filter = (request.args.get("status") or "").strip()
    pq = Project.query
    if q:
        like = f"%{q}%"
        pq = pq.filter(db.or_(Project.project_name.ilike(like), Project.project_code.ilike(like), Project.city.ilike(like)))
    if status_filter:
        pq = pq.filter(Project.project_status == status_filter)
    all_projects = pq.order_by(Project.id.desc()).all()
    return render_template("admin/projects.html", projects=all_projects, q=q, status_filter=status_filter)


@admin_bp.route("/bookings")
@role_required("super_admin", "admin", "sales_manager", "accounts_exec")
def bookings():
    status_filter = (request.args.get("status") or "").strip()
    bq = Booking.query
    if status_filter:
        bq = bq.filter(Booking.status == status_filter)
    items = bq.order_by(Booking.id.desc()).all()
    return render_template("admin/bookings.html", bookings=items, status_filter=status_filter)


@admin_bp.route("/bookings/<int:booking_id>/status", methods=["POST"])
@role_required("super_admin", "admin", "sales_manager")
def update_booking_status(booking_id):
    booking = Booking.query.get_or_404(booking_id)
    new_status = (request.form.get("status") or "").strip()
    allowed = ("Confirmed", "Booked", "Rejected", "Cancelled")
    if new_status not in allowed:
        flash("Invalid booking status.", "danger")
        return redirect(url_for("admin.bookings"))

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
    flash(f"Booking {booking.booking_code} marked as {new_status}.", "success")
    return redirect(url_for("admin.bookings"))


@admin_bp.route("/bookings/<int:booking_id>/payments", methods=["POST"])
@role_required("super_admin", "admin", "accounts_exec")
def record_payment(booking_id):
    booking = Booking.query.get_or_404(booking_id)
    amount_raw = (request.form.get("amount") or "").strip()
    mode = (request.form.get("payment_mode") or "UPI").strip()
    ref_no = (request.form.get("reference_no") or "").strip()

    try:
        amount = float(amount_raw)
        if amount <= 0:
            raise ValueError()
    except ValueError:
        flash("Please enter a valid payment amount greater than zero.", "danger")
        return redirect(url_for("admin.bookings"))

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
    flash(f"Payment of {amount:.2f} recorded for {booking.booking_code}.", "success")
    return redirect(url_for("admin.bookings"))