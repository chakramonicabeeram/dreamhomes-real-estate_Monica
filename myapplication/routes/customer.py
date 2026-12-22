from datetime import datetime, timezone
from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from extensions import db
from models import ACTIVE_BOOKING_STATUSES, AuditLog, Booking, Notification, Property, SiteVisit, User
from myapplication.routes import role_required
from myapplication.services.mailer import send_auto_email

customer_bp = Blueprint("customer", __name__, url_prefix="/portal")


@customer_bp.route("/dashboard")
@role_required("customer", "admin", "super_admin")
def dashboard():
    user_id = session.get("user_id")
    status_filter = (request.args.get("status") or "").strip()

    bq = Booking.query.filter_by(customer_id=user_id)
    if status_filter:
        bq = bq.filter(Booking.status == status_filter)
    bookings = bq.order_by(Booking.id.desc()).all()

    visits = SiteVisit.query.filter_by(customer_id=user_id).order_by(SiteVisit.id.desc()).all()
    notifications = Notification.query.filter_by(user_id=user_id).order_by(Notification.id.desc()).limit(15).all()
    return render_template(
        "customer/dashboard.html",
        bookings=bookings,
        visits=visits,
        notifications=notifications,
        status_filter=status_filter,
    )


@customer_bp.route("/broker-dashboard")
@role_required("broker", "admin", "super_admin")
def broker_dashboard():
    user_id = session.get("user_id")
    status_filter = (request.args.get("status") or "").strip()
    bq = Booking.query.filter_by(broker_id=user_id)
    if status_filter:
        bq = bq.filter(Booking.status == status_filter)
    referred_bookings = bq.order_by(Booking.id.desc()).all()
    return render_template(
        "customer/broker_dashboard.html",
        bookings=referred_bookings,
        status_filter=status_filter,
    )


@customer_bp.route("/book/<int:property_id>", methods=["POST"])
@role_required("customer", "broker", "admin", "super_admin")
def create_booking(property_id):
    prop = Property.query.get_or_404(property_id)
    if prop.status != "Available":
        flash("This property is not available for booking.", "warning")
        return redirect(url_for("property.property_detail", property_id=property_id))

    existing_active = Booking.query.filter(
        Booking.property_id == prop.id,
        Booking.status.in_(ACTIVE_BOOKING_STATUSES),
    ).first()
    if existing_active:
        flash("An active booking already exists for this property.", "warning")
        return redirect(url_for("property.property_detail", property_id=property_id))

    user_id = session.get("user_id")
    role = (session.get("role") or "customer").lower()
    amount_raw = (request.form.get("token_amount") or request.form.get("booking_amount") or "").strip()
    notes = (request.form.get("notes") or "").strip()

    try:
        booking_amount = float(amount_raw) if amount_raw else float(prop.price or 0.0)
        if booking_amount <= 0:
            raise ValueError("Booking amount must be greater than zero.")
    except ValueError as exc:
        flash(str(exc) if str(exc) else "Please enter a valid booking amount.", "danger")
        return redirect(url_for("property.property_detail", property_id=property_id))

    now_utc = datetime.now(timezone.utc)
    booking_code = f"DH-BK-{int(now_utc.timestamp())}-{prop.id}"
    booking = Booking(
        booking_code=booking_code,
        property_id=prop.id,
        customer_id=user_id,
        broker_id=user_id if role == "broker" else None,
        booking_amount=booking_amount,
        status="Pending Approval",
        notes=notes or None,
    )
    prop.status = "Booking Pending Approval"
    db.session.add(booking)
    db.session.flush()

    customer = User.query.get(user_id)
    for staff in User.query.filter(User.role.in_(("super_admin", "admin", "sales_manager"))).all():
        db.session.add(
            Notification(
                user_id=staff.id,
                title="New Booking Request",
                message=f"Booking {booking_code} submitted for {prop.title}.",
            )
        )

    if customer and customer.email:
        send_auto_email(
            customer.email,
            f"DreamHomes CRM - Booking Request {booking_code}",
            f"Hi {customer.full_name},\n\nYour booking request {booking_code} for {prop.title} is pending approval.",
        )

    db.session.add(
        AuditLog(
            actor_id=user_id,
            action="CREATE_BOOKING",
            entity_type="Booking",
            entity_id=booking.id,
            details=f"Code: {booking_code}, Property: {prop.id}",
        )
    )
    db.session.commit()

    flash(f"Booking request {booking_code} submitted for {prop.title}!", "success")
    if role == "broker":
        return redirect(url_for("customer.broker_dashboard"))
    return redirect(url_for("customer.dashboard"))


@customer_bp.route("/visit/<int:property_id>", methods=["POST"])
def schedule_visit(property_id):
    prop = Property.query.get_or_404(property_id)
    visitor_name = (request.form.get("visitor_name") or session.get("full_name") or "").strip()
    visitor_phone = (request.form.get("visitor_phone") or "").strip()
    visit_date_str = (request.form.get("visit_date") or "").strip()
    notes = (request.form.get("notes") or "").strip()

    if not visitor_name or not visitor_phone:
        flash("Visitor name and phone number are required to schedule a visit.", "danger")
        return redirect(url_for("property.property_detail", property_id=property_id))

    try:
        visit_dt = (
            datetime.strptime(visit_date_str, "%Y-%m-%dT%H:%M")
            if "T" in visit_date_str
            else datetime.strptime(visit_date_str, "%Y-%m-%d")
        )
    except ValueError:
        flash("Please choose a valid site visit date.", "danger")
        return redirect(url_for("property.property_detail", property_id=property_id))

    customer_id = session.get("user_id")
    if not customer_id:
        flash("Please log in (or use Google Mail login) to save a site visit to your portal.", "warning")
        return redirect(url_for("auth.login"))

    visit = SiteVisit(
        property_id=prop.id,
        customer_id=customer_id,
        visit_date=visit_dt,
        status="Scheduled",
        notes=f"{visitor_name} ({visitor_phone}) - {notes}".strip(" -"),
    )
    db.session.add(visit)

    customer = User.query.get(customer_id)
    if customer and customer.email:
        send_auto_email(
            customer.email,
            f"DreamHomes CRM - Site Visit Scheduled ({prop.title})",
            f"Hi {customer.full_name},\n\nYour site visit for {prop.title} is scheduled for {visit_dt.strftime('%Y-%m-%d %H:%M')}.",
        )

    db.session.commit()
    flash(f"Site visit scheduled for {prop.title} on {visit_dt.strftime('%Y-%m-%d')}.", "success")
    return redirect(url_for("property.property_detail", property_id=property_id))