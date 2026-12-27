import os
import uuid
from datetime import datetime, timezone

from flask import Blueprint, current_app, jsonify, request, session
from werkzeug.utils import secure_filename

from extensions import db
from models import (
    ACTIVE_BOOKING_STATUSES,
    AuditLog,
    Booking,
    Lead,
    Notification,
    Project,
    Property,
    PropertyImage,
    SiteVisit,
    User,
)
from myapplication.routes import role_required
from myapplication.services.mailer import send_auto_email

api_portal_bp = Blueprint("api_portal", __name__, url_prefix="/api")

PROPERTY_EDIT_ROLES = ("super_admin", "admin", "sales_manager", "doc_exec")


def _parse_int(raw):
    raw = str(raw or "").strip()
    if not raw:
        return None
    return int(raw)


def _parse_float(raw, default=None):
    raw = str(raw or "").strip()
    if not raw:
        return default
    return float(raw)


def _save_property_image(file_storage):
    if not file_storage or not file_storage.filename:
        return None
    filename = secure_filename(file_storage.filename)
    if "." not in filename:
        raise ValueError("Invalid image filename.")
    ext = filename.rsplit(".", 1)[1].lower()
    allowed = current_app.config.get(
        "ALLOWED_IMAGE_EXTENSIONS", {"png", "jpg", "jpeg", "webp", "gif"}
    )
    if ext not in allowed:
        raise ValueError("Only PNG, JPG, JPEG, WEBP, and GIF images are allowed.")

    upload_dir = os.path.join(current_app.config["UPLOAD_FOLDER"], "properties")
    os.makedirs(upload_dir, exist_ok=True)
    stored_name = f"{uuid.uuid4().hex}.{ext}"
    file_storage.save(os.path.join(upload_dir, stored_name))
    return f"uploads/properties/{stored_name}"


def _delete_local_upload(rel_path):
    if not rel_path or not rel_path.startswith("uploads/"):
        return
    full_path = os.path.join(
        current_app.config["UPLOAD_FOLDER"], rel_path.replace("uploads/", "", 1)
    )
    if os.path.isfile(full_path):
        try:
            os.remove(full_path)
        except OSError:
            pass


def _can_manage_property() -> bool:
    return (session.get("role") or "").lower() in PROPERTY_EDIT_ROLES


def _serialize_property(prop: Property, include_gallery: bool = False):
    data = {
        "id": prop.id,
        "property_code": prop.property_code,
        "title": prop.title,
        "property_type": prop.property_type,
        "phase": prop.phase or "",
        "sector": prop.sector or "",
        "facing": prop.facing or "",
        "project_id": prop.project_id,
        "project_name": prop.project.project_name if prop.project else "",
        "location": prop.location,
        "city": prop.city,
        "area_sqft": prop.area_sqft,
        "price": prop.price,
        "status": prop.status,
        "image_url": prop.image_url,
        "image_src": (
            f"/static/{prop.image_url.lstrip('/')}"
            if prop.image_url and not prop.image_url.startswith("http")
            else prop.image_url
        ),
        "description": prop.description or "",
    }
    if include_gallery:
        gallery = []
        for img in prop.images.all():
            gallery.append(
                {
                    "id": img.id,
                    "image_url": img.image_url,
                    "image_src": (
                        f"/static/{img.image_url.lstrip('/')}"
                        if img.image_url and not img.image_url.startswith("http")
                        else img.image_url
                    ),
                    "caption": img.caption or prop.title,
                }
            )
        data["images"] = gallery
    return data


def _serialize_booking(b: Booking):
    paid = sum(float(p.amount or 0) for p in (b.payments or []))
    return {
        "id": b.id,
        "booking_code": b.booking_code,
        "property_id": b.property_id,
        "property_title": b.property.title if b.property else "",
        "customer_name": b.customer.full_name if b.customer else "",
        "broker_name": b.broker.full_name if b.broker else "",
        "booking_amount": float(b.booking_amount or 0),
        "total_paid": paid,
        "status": b.status,
        "notes": b.notes or "",
    }


@api_portal_bp.get("/home")
def api_home():
    featured = Property.query.order_by(Property.id.desc()).limit(6).all()
    projects = Project.query.order_by(Project.id.desc()).all()
    return jsonify(
        {
            "properties": [_serialize_property(p) for p in featured],
            "projects": [
                {
                    "id": pr.id,
                    "project_code": pr.project_code,
                    "project_name": pr.project_name,
                    "project_type": pr.project_type,
                    "location": pr.location,
                    "city": pr.city,
                    "total_area": pr.total_area,
                    "area_unit": pr.area_unit,
                    "project_status": pr.project_status,
                }
                for pr in projects
            ],
        }
    )


@api_portal_bp.get("/properties")
def api_list_properties():
    q = (request.args.get("q") or "").strip()
    prop_type = (request.args.get("type") or "").strip()
    status = (request.args.get("status") or "").strip()
    project_id = _parse_int(request.args.get("project_id") or "")
    phase = (request.args.get("phase") or "").strip()
    sector = (request.args.get("sector") or "").strip()
    facing = (request.args.get("facing") or "").strip()
    min_price = _parse_float(request.args.get("min_price") or "")
    max_price = _parse_float(request.args.get("max_price") or "")
    min_area = _parse_float(request.args.get("min_area") or "")
    max_area = _parse_float(request.args.get("max_area") or "")

    query = Property.query
    if q:
        like = f"%{q}%"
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
    if project_id:
        query = query.filter(Property.project_id == project_id)
    if phase:
        query = query.filter(Property.phase.ilike(f"%{phase}%"))
    if sector:
        query = query.filter(Property.sector.ilike(f"%{sector}%"))
    if facing:
        query = query.filter(Property.facing == facing)
    if min_price is not None:
        query = query.filter(Property.price >= min_price)
    if max_price is not None:
        query = query.filter(Property.price <= max_price)
    if min_area is not None:
        query = query.filter(Property.area_sqft >= min_area)
    if max_area is not None:
        query = query.filter(Property.area_sqft <= max_area)

    items = query.order_by(Property.id.desc()).all()
    projects = Project.query.order_by(Project.project_name.asc()).all()
    return jsonify(
        {
            "properties": [_serialize_property(p) for p in items],
            "projects": [
                {"id": pr.id, "project_name": pr.project_name, "project_code": pr.project_code}
                for pr in projects
            ],
            "can_manage": _can_manage_property(),
        }
    )


@api_portal_bp.get("/properties/<int:property_id>")
def api_property_detail(property_id):
    prop = Property.query.get_or_404(property_id)
    return jsonify(
        {
            "property": _serialize_property(prop, include_gallery=True),
            "can_manage": _can_manage_property(),
        }
    )


@api_portal_bp.post("/properties")
@role_required(*PROPERTY_EDIT_ROLES)
def api_create_property():
    is_json = request.is_json
    data = request.get_json(silent=True) if is_json else request.form

    property_code = (data.get("property_code") or "").strip().upper()
    title = (data.get("title") or "").strip()
    property_type = (data.get("property_type") or "Plot").strip()
    phase = (data.get("phase") or "").strip()
    sector = (data.get("sector") or "").strip()
    facing = (data.get("facing") or "").strip()
    project_id_raw = data.get("project_id") or ""
    location = (data.get("location") or "").strip()
    city = (data.get("city") or "").strip()
    area_raw = data.get("area_sqft") or ""
    price_raw = data.get("price") or ""
    status = (data.get("status") or "Available").strip()
    image_url = (data.get("image_url") or "").strip()
    description = (data.get("description") or "").strip()

    if not property_code or not title or not location or not city or str(price_raw).strip() == "":
        return jsonify(
            {"error": "Property code, title, location, city, and price are required."}
        ), 400
    if Property.query.filter_by(property_code=property_code).first():
        return jsonify({"error": "Property code already exists."}), 409

    try:
        project_id = _parse_int(project_id_raw)
        area_sqft = _parse_float(area_raw)
        price = _parse_float(price_raw, default=0.0)
        if price < 0 or (area_sqft is not None and area_sqft < 0):
            raise ValueError("Negative values are not allowed.")
        uploaded_main = None if is_json else _save_property_image(request.files.get("image_file"))
        extra_files = [] if is_json else request.files.getlist("gallery_files")
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    prop = Property(
        property_code=property_code,
        title=title,
        property_type=property_type,
        phase=phase or None,
        sector=sector or None,
        facing=facing or None,
        project_id=project_id,
        location=location,
        city=city,
        area_sqft=area_sqft,
        price=price,
        status=status,
        image_url=uploaded_main or (image_url or None),
        description=description or None,
    )
    db.session.add(prop)
    db.session.flush()

    for gf in extra_files:
        if gf and gf.filename:
            try:
                rel = _save_property_image(gf)
                db.session.add(
                    PropertyImage(
                        property_id=prop.id,
                        image_url=rel,
                        caption=title,
                        uploaded_by_id=session.get("user_id"),
                    )
                )
                if not prop.image_url:
                    prop.image_url = rel
            except ValueError:
                pass

    db.session.add(
        AuditLog(
            actor_id=session.get("user_id"),
            action="CREATE_PROPERTY",
            entity_type="Property",
            entity_id=prop.id,
            details=f"Code: {prop.property_code}",
        )
    )
    db.session.commit()
    return jsonify(
        {
            "message": f"Property '{title}' added to inventory.",
            "property": _serialize_property(prop, include_gallery=True),
        }
    ), 201


@api_portal_bp.put("/properties/<int:property_id>")
@role_required(*PROPERTY_EDIT_ROLES)
def api_update_property(property_id):
    prop = Property.query.get_or_404(property_id)
    is_json = request.is_json
    data = request.get_json(silent=True) if is_json else request.form

    property_code = (data.get("property_code") or "").strip().upper()
    title = (data.get("title") or "").strip()
    property_type = (data.get("property_type") or prop.property_type).strip()
    phase = (data.get("phase") or "").strip()
    sector = (data.get("sector") or "").strip()
    facing = (data.get("facing") or "").strip()
    project_id_raw = data.get("project_id") or ""
    location = (data.get("location") or "").strip()
    city = (data.get("city") or "").strip()
    area_raw = data.get("area_sqft") or ""
    price_raw = data.get("price") or ""
    status = (data.get("status") or prop.status).strip()
    image_url = (data.get("image_url") or "").strip()
    description = (data.get("description") or "").strip()

    if not property_code or not title or not location or not city or str(price_raw).strip() == "":
        return jsonify(
            {"error": "Property code, title, location, city, and price are required."}
        ), 400
    if Property.query.filter(Property.property_code == property_code, Property.id != prop.id).first():
        return jsonify({"error": "Another property already uses that code."}), 409

    try:
        project_id = _parse_int(project_id_raw)
        area_sqft = _parse_float(area_raw)
        price = _parse_float(price_raw, default=prop.price)
        if price < 0 or (area_sqft is not None and area_sqft < 0):
            raise ValueError("Negative values are not allowed.")
        uploaded_main = None if is_json else _save_property_image(request.files.get("image_file"))
        extra_files = [] if is_json else request.files.getlist("gallery_files")
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    prop.property_code = property_code
    prop.title = title
    prop.property_type = property_type
    prop.phase = phase or None
    prop.sector = sector or None
    prop.facing = facing or None
    prop.project_id = project_id
    prop.location = location
    prop.city = city
    prop.area_sqft = area_sqft
    prop.price = price
    prop.status = status
    prop.description = description or None
    if uploaded_main:
        _delete_local_upload(prop.image_url)
        prop.image_url = uploaded_main
    elif image_url:
        prop.image_url = image_url

    for gf in extra_files:
        if gf and gf.filename:
            try:
                rel = _save_property_image(gf)
                db.session.add(
                    PropertyImage(
                        property_id=prop.id,
                        image_url=rel,
                        caption=title,
                        uploaded_by_id=session.get("user_id"),
                    )
                )
            except ValueError:
                pass

    db.session.add(
        AuditLog(
            actor_id=session.get("user_id"),
            action="UPDATE_PROPERTY",
            entity_type="Property",
            entity_id=prop.id,
            details=f"Status: {prop.status}",
        )
    )
    db.session.commit()
    return jsonify(
        {
            "message": f"Property '{prop.title}' updated.",
            "property": _serialize_property(prop, include_gallery=True),
        }
    )


@api_portal_bp.post("/properties/<int:property_id>/images/<int:image_id>/delete")
@role_required(*PROPERTY_EDIT_ROLES)
def api_delete_property_image(property_id, image_id):
    img = PropertyImage.query.filter_by(id=image_id, property_id=property_id).first_or_404()
    prop = Property.query.get_or_404(property_id)

    rel_path = img.image_url
    _delete_local_upload(rel_path)
    db.session.delete(img)

    if prop.image_url == rel_path:
        next_img = PropertyImage.query.filter_by(property_id=property_id).first()
        prop.image_url = next_img.image_url if next_img else None

    db.session.commit()
    return jsonify({"message": "Property image deleted."})


@api_portal_bp.delete("/properties/<int:property_id>")
@role_required("super_admin", "admin")
def api_delete_property(property_id):
    prop = Property.query.get_or_404(property_id)
    _delete_local_upload(prop.image_url)
    for img in prop.images.all():
        _delete_local_upload(img.image_url)

    db.session.add(
        AuditLog(
            actor_id=session.get("user_id"),
            action="DELETE_PROPERTY",
            entity_type="Property",
            entity_id=prop.id,
            details=f"Code: {prop.property_code}",
        )
    )
    db.session.delete(prop)
    db.session.commit()
    return jsonify({"message": "Property deleted from inventory."})


@api_portal_bp.post("/enquiry")
def api_submit_enquiry():
    data = request.get_json(silent=True) or request.form
    full_name = (data.get("full_name") or "").strip()
    phone = (data.get("phone") or "").strip()
    email = (data.get("email") or "").strip().lower()
    preferred_type = (data.get("preferred_type") or "").strip()
    notes = (data.get("notes") or "").strip()

    if not full_name or not phone:
        return jsonify({"error": "Please provide your name and phone number for an enquiry."}), 400

    lead = Lead(
        full_name=full_name,
        phone=phone,
        email=email or None,
        source="Website",
        status="New",
        notes=f"Preferred Type: {preferred_type}. {notes}".strip(),
    )
    db.session.add(lead)

    for admin in User.query.filter(User.role.in_(("super_admin", "admin"))).all():
        db.session.add(
            Notification(
                user_id=admin.id,
                title="New Property Enquiry",
                message=f"{full_name} ({phone}) enquired about {preferred_type or 'properties'}.",
            )
        )

    if email:
        send_auto_email(
            email,
            "DreamHomes CRM - Enquiry Received",
            f"Hi {full_name},\n\nThank you for contacting DreamHomes. Our sales team will follow up shortly.",
        )

    db.session.commit()
    return jsonify({"message": "Thank you! Your enquiry has been recorded by Dream Homes."}), 201


@api_portal_bp.get("/portal/dashboard")
@role_required("customer", "admin", "super_admin")
def api_customer_dashboard():
    user_id = session.get("user_id")
    status_filter = (request.args.get("status") or "").strip()

    bq = Booking.query.filter_by(customer_id=user_id)
    if status_filter:
        bq = bq.filter(Booking.status == status_filter)
    bookings = [_serialize_booking(b) for b in bq.order_by(Booking.id.desc()).all()]

    visits = [
        {
            "id": v.id,
            "property_id": v.property_id,
            "property_title": v.property.title if v.property else "",
            "visit_date": v.visit_date.strftime("%Y-%m-%d %H:%M") if v.visit_date else "",
            "status": v.status,
            "notes": v.notes or "",
        }
        for v in SiteVisit.query.filter_by(customer_id=user_id).order_by(SiteVisit.id.desc()).all()
    ]

    notifications = [
        {
            "id": n.id,
            "title": n.title,
            "message": n.message,
            "is_read": bool(n.is_read),
        }
        for n in Notification.query.filter_by(user_id=user_id)
        .order_by(Notification.id.desc())
        .limit(15)
        .all()
    ]
    return jsonify({"bookings": bookings, "visits": visits, "notifications": notifications})


@api_portal_bp.get("/portal/broker-dashboard")
@role_required("broker", "admin", "super_admin")
def api_broker_dashboard():
    user_id = session.get("user_id")
    status_filter = (request.args.get("status") or "").strip()
    bq = Booking.query.filter_by(broker_id=user_id)
    if status_filter:
        bq = bq.filter(Booking.status == status_filter)
    bookings = [_serialize_booking(b) for b in bq.order_by(Booking.id.desc()).all()]
    return jsonify({"bookings": bookings})


@api_portal_bp.post("/portal/book/<int:property_id>")
@role_required("customer", "broker", "admin", "super_admin")
def api_create_booking(property_id):
    prop = Property.query.get_or_404(property_id)
    if prop.status != "Available":
        return jsonify({"error": "This property is not available for booking."}), 409

    existing_active = Booking.query.filter(
        Booking.property_id == prop.id,
        Booking.status.in_(ACTIVE_BOOKING_STATUSES),
    ).first()
    if existing_active:
        return jsonify({"error": "An active booking already exists for this property."}), 409

    data = request.get_json(silent=True) or request.form
    user_id = session.get("user_id")
    role = (session.get("role") or "customer").lower()
    amount_raw = str(data.get("token_amount") or data.get("booking_amount") or "").strip()
    notes = (data.get("notes") or "").strip()

    try:
        booking_amount = float(amount_raw) if amount_raw else float(prop.price or 0.0)
        if booking_amount <= 0:
            raise ValueError("Booking amount must be greater than zero.")
    except ValueError as exc:
        return jsonify({"error": str(exc) or "Please enter a valid booking amount."}), 400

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
    for staff in User.query.filter(
        User.role.in_(("super_admin", "admin", "sales_manager"))
    ).all():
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

    return jsonify(
        {
            "message": f"Booking request {booking_code} submitted for {prop.title}!",
            "booking": _serialize_booking(booking),
        }
    ), 201


@api_portal_bp.post("/portal/visit/<int:property_id>")
def api_schedule_visit(property_id):
    customer_id = session.get("user_id")
    if not customer_id:
        return jsonify(
            {"error": "Please log in (or use Google Mail login) to save a site visit to your portal."}
        ), 401

    prop = Property.query.get_or_404(property_id)
    data = request.get_json(silent=True) or request.form
    visitor_name = (data.get("visitor_name") or session.get("full_name") or "").strip()
    visitor_phone = (data.get("visitor_phone") or "").strip()
    visit_date_str = (data.get("visit_date") or "").strip()
    notes = (data.get("notes") or "").strip()

    if not visitor_name or not visitor_phone:
        return jsonify(
            {"error": "Visitor name and phone number are required to schedule a visit."}
        ), 400

    try:
        visit_dt = (
            datetime.strptime(visit_date_str, "%Y-%m-%dT%H:%M")
            if "T" in visit_date_str
            else datetime.strptime(visit_date_str, "%Y-%m-%d")
        )
    except ValueError:
        return jsonify({"error": "Please choose a valid site visit date."}), 400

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
    return jsonify(
        {
            "message": f"Site visit scheduled for {prop.title} on {visit_dt.strftime('%Y-%m-%d')}.",
            "id": visit.id,
        }
    ), 201