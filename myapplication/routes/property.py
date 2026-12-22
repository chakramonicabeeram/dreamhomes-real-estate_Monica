import os
import uuid
from flask import Blueprint, current_app, flash, redirect, render_template, request, session, url_for
from werkzeug.utils import secure_filename

from extensions import db
from models import AuditLog, Lead, Notification, Project, Property, PropertyImage, User
from myapplication.routes import role_required
from myapplication.services.mailer import send_auto_email

property_bp = Blueprint("property", __name__)

PROPERTY_EDIT_ROLES = ("super_admin", "admin", "sales_manager", "doc_exec")


def _parse_int(raw: str):
    raw = (raw or "").strip()
    if not raw:
        return None
    return int(raw)


def _parse_float(raw: str, default=None):
    raw = (raw or "").strip()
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
    allowed = current_app.config.get("ALLOWED_IMAGE_EXTENSIONS", {"png", "jpg", "jpeg", "webp", "gif"})
    if ext not in allowed:
        raise ValueError("Only PNG, JPG, JPEG, WEBP, and GIF images are allowed.")

    upload_dir = os.path.join(current_app.config["UPLOAD_FOLDER"], "properties")
    os.makedirs(upload_dir, exist_ok=True)
    stored_name = f"{uuid.uuid4().hex}.{ext}"
    file_storage.save(os.path.join(upload_dir, stored_name))
    return f"uploads/properties/{stored_name}"


def _delete_local_upload(rel_path: str):
    if not rel_path or not rel_path.startswith("uploads/"):
        return
    full_path = os.path.join(current_app.config["UPLOAD_FOLDER"], rel_path.replace("uploads/", "", 1))
    if os.path.isfile(full_path):
        try:
            os.remove(full_path)
        except OSError:
            pass


def _can_manage_property() -> bool:
    return (session.get("role") or "").lower() in PROPERTY_EDIT_ROLES


@property_bp.route("/")
def home():
    featured = Property.query.order_by(Property.id.desc()).limit(6).all()
    projects = Project.query.order_by(Project.id.desc()).all()
    return render_template("properties/index.html", properties=featured, projects=projects)


@property_bp.route("/properties")
def list_properties():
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
    return render_template(
        "properties/list.html",
        properties=items,
        projects=projects,
        q=q,
        selected_type=prop_type,
        selected_status=status,
        selected_project_id=project_id,
        phase=phase,
        sector=sector,
        facing=facing,
        min_price=request.args.get("min_price", ""),
        max_price=request.args.get("max_price", ""),
        min_area=request.args.get("min_area", ""),
        max_area=request.args.get("max_area", ""),
        can_manage=_can_manage_property(),
    )


@property_bp.route("/properties/<int:property_id>")
def property_detail(property_id):
    prop = Property.query.get_or_404(property_id)
    return render_template(
        "properties/detail.html",
        prop=prop,
        can_manage=_can_manage_property(),
    )


@property_bp.route("/properties/new", methods=["GET", "POST"])
@role_required(*PROPERTY_EDIT_ROLES)
def create_property():
    projects = Project.query.order_by(Project.project_name.asc()).all()
    if request.method == "POST":
        property_code = (request.form.get("property_code") or "").strip().upper()
        title = (request.form.get("title") or "").strip()
        property_type = (request.form.get("property_type") or "Plot").strip()
        phase = (request.form.get("phase") or "").strip()
        sector = (request.form.get("sector") or "").strip()
        facing = (request.form.get("facing") or "").strip()
        project_id_raw = request.form.get("project_id") or ""
        location = (request.form.get("location") or "").strip()
        city = (request.form.get("city") or "").strip()
        area_raw = request.form.get("area_sqft") or ""
        price_raw = request.form.get("price") or ""
        status = (request.form.get("status") or "Available").strip()
        image_url = (request.form.get("image_url") or "").strip()
        description = (request.form.get("description") or "").strip()

        if not property_code or not title or not location or not city or not price_raw:
            flash("Property code, title, location, city, and price are required.", "danger")
            return render_template("properties/create.html", projects=projects, prop=None, mode="create")

        if Property.query.filter_by(property_code=property_code).first():
            flash("Property code already exists.", "warning")
            return render_template("properties/create.html", projects=projects, prop=None, mode="create")

        try:
            project_id = _parse_int(project_id_raw)
            area_sqft = _parse_float(area_raw)
            price = _parse_float(price_raw, default=0.0)
            if price < 0 or (area_sqft is not None and area_sqft < 0):
                raise ValueError("Negative values are not allowed.")
            uploaded_main = _save_property_image(request.files.get("image_file"))
            extra_files = request.files.getlist("gallery_files")
        except ValueError as exc:
            flash(str(exc), "danger")
            return render_template("properties/create.html", projects=projects, prop=None, mode="create")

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
                except ValueError as exc:
                    flash(str(exc), "warning")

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
        flash(f"Property '{title}' added to inventory.", "success")
        return redirect(url_for("property.property_detail", property_id=prop.id))

    return render_template("properties/create.html", projects=projects, prop=None, mode="create")


@property_bp.route("/properties/<int:property_id>/edit", methods=["GET", "POST"])
@role_required(*PROPERTY_EDIT_ROLES)
def edit_property(property_id):
    prop = Property.query.get_or_404(property_id)
    projects = Project.query.order_by(Project.project_name.asc()).all()

    if request.method == "POST":
        property_code = (request.form.get("property_code") or "").strip().upper()
        title = (request.form.get("title") or "").strip()
        property_type = (request.form.get("property_type") or prop.property_type).strip()
        phase = (request.form.get("phase") or "").strip()
        sector = (request.form.get("sector") or "").strip()
        facing = (request.form.get("facing") or "").strip()
        project_id_raw = request.form.get("project_id") or ""
        location = (request.form.get("location") or "").strip()
        city = (request.form.get("city") or "").strip()
        area_raw = request.form.get("area_sqft") or ""
        price_raw = request.form.get("price") or ""
        status = (request.form.get("status") or prop.status).strip()
        image_url = (request.form.get("image_url") or "").strip()
        description = (request.form.get("description") or "").strip()

        if not property_code or not title or not location or not city or not price_raw:
            flash("Property code, title, location, city, and price are required.", "danger")
            return render_template("properties/create.html", projects=projects, prop=prop, mode="edit")

        duplicate = Property.query.filter(
            Property.property_code == property_code, Property.id != prop.id
        ).first()
        if duplicate:
            flash("Another property already uses that code.", "warning")
            return render_template("properties/create.html", projects=projects, prop=prop, mode="edit")

        try:
            project_id = _parse_int(project_id_raw)
            area_sqft = _parse_float(area_raw)
            price = _parse_float(price_raw, default=prop.price)
            if price < 0 or (area_sqft is not None and area_sqft < 0):
                raise ValueError("Negative values are not allowed.")
            uploaded_main = _save_property_image(request.files.get("image_file"))
            extra_files = request.files.getlist("gallery_files")
        except ValueError as exc:
            flash(str(exc), "danger")
            return render_template("properties/create.html", projects=projects, prop=prop, mode="edit")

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
                except ValueError as exc:
                    flash(str(exc), "warning")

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
        flash(f"Property '{prop.title}' updated.", "success")
        return redirect(url_for("property.property_detail", property_id=prop.id))

    return render_template("properties/create.html", projects=projects, prop=prop, mode="edit")


@property_bp.route("/properties/<int:property_id>/images/<int:image_id>/delete", methods=["POST"])
@role_required(*PROPERTY_EDIT_ROLES)
def delete_property_image(property_id, image_id):
    img = PropertyImage.query.filter_by(id=image_id, property_id=property_id).first_or_404()
    prop = Property.query.get_or_404(property_id)

    rel_path = img.image_url
    _delete_local_upload(rel_path)
    db.session.delete(img)

    if prop.image_url == rel_path:
        next_img = PropertyImage.query.filter_by(property_id=property_id).first()
        prop.image_url = next_img.image_url if next_img else None

    db.session.add(
        AuditLog(
            actor_id=session.get("user_id"),
            action="DELETE_PROPERTY_IMAGE",
            entity_type="PropertyImage",
            entity_id=image_id,
            details=f"Property: {property_id}",
        )
    )
    db.session.commit()
    flash("Property image deleted.", "info")
    return redirect(url_for("property.property_detail", property_id=property_id))


@property_bp.route("/properties/<int:property_id>/delete", methods=["POST"])
@role_required("super_admin", "admin")
def delete_property(property_id):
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
    flash("Property deleted from inventory.", "info")
    return redirect(url_for("property.list_properties"))


@property_bp.route("/enquiry", methods=["POST"])
def submit_enquiry():
    full_name = (request.form.get("full_name") or "").strip()
    phone = (request.form.get("phone") or "").strip()
    email = (request.form.get("email") or "").strip().lower()
    preferred_type = (request.form.get("preferred_type") or "").strip()
    notes = (request.form.get("notes") or "").strip()

    if not full_name or not phone:
        flash("Please provide your name and phone number for an enquiry.", "danger")
        return redirect(url_for("property.home"))

    lead = Lead(
        full_name=full_name,
        phone=phone,
        email=email or None,
        source="Website",
        status="New",
        notes=f"Preferred Type: {preferred_type}. {notes}".strip(),
    )
    db.session.add(lead)

    admins = User.query.filter(User.role.in_(("super_admin", "admin"))).all()
    for admin in admins:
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
    flash("Thank you! Your enquiry has been recorded by Dream Homes.", "success")
    return redirect(url_for("property.home"))