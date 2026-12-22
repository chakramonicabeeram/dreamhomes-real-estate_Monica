from datetime import datetime, timezone
from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from extensions import db

ROLE_CHOICES = (
    "super_admin",
    "admin",
    "sales_manager",
    "sales_agent",
    "accounts_exec",
    "doc_exec",
    "site_coordinator",
    "broker",
    "customer",
)
STAFF_ROLES = ("super_admin", "admin", "sales_manager", "sales_agent", "accounts_exec", "doc_exec", "site_coordinator")
PROPERTY_MANAGER_ROLES = ("super_admin", "admin", "sales_manager", "doc_exec")
APPROVAL_CHOICES = ("pending", "approved", "hold", "rejected")
ACTIVE_BOOKING_STATUSES = ("Pending", "Reserved", "Booking Requested", "Pending Approval", "Confirmed", "Booked", "Agreement Pending")


def _utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(180), unique=True, nullable=False, index=True)
    phone = db.Column(db.String(25), nullable=True)
    profile_photo = db.Column(db.String(255), nullable=True)
    password_hash = db.Column(db.String(255), nullable=True)

    auth_provider = db.Column(db.String(30), nullable=False, default="local")
    google_sub = db.Column(db.String(255), unique=True, nullable=True, index=True)

    role = db.Column(db.String(30), nullable=False, default="customer")
    approval_status = db.Column(db.String(30), nullable=False, default="pending")
    is_active = db.Column(db.Boolean, nullable=False, default=True)

    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=_utcnow, onupdate=_utcnow, nullable=False)

    def set_password(self, password: str) -> None:
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        if not self.password_hash:
            return False
        return check_password_hash(self.password_hash, password)

    @property
    def is_admin_role(self) -> bool:
        return self.role in ("super_admin", "admin")

    @property
    def can_manage_properties(self) -> bool:
        return self.role in PROPERTY_MANAGER_ROLES

    @property
    def mobile(self):
        return self.phone

    @mobile.setter
    def mobile(self, value):
        self.phone = value

    def get_id(self):
        return str(self.id)


class Project(db.Model):
    __tablename__ = "projects"

    id = db.Column(db.Integer, primary_key=True)
    project_code = db.Column(db.String(50), unique=True, nullable=False, index=True)
    project_name = db.Column(db.String(160), nullable=False)
    project_type = db.Column(db.String(80), nullable=False)
    location = db.Column(db.String(160), nullable=False)
    city = db.Column(db.String(100), nullable=False)
    total_area = db.Column(db.Float, nullable=False, default=0.0)
    area_unit = db.Column(db.String(30), nullable=False, default="Acres")
    project_status = db.Column(db.String(40), nullable=False, default="Active")
    description = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False)


class Property(db.Model):
    __tablename__ = "properties"

    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(
        db.Integer,
        db.ForeignKey("projects.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    property_code = db.Column(db.String(60), unique=True, nullable=True, index=True)
    title = db.Column(db.String(180), nullable=False)
    property_type = db.Column(db.String(60), nullable=False, default="Plot")
    phase = db.Column(db.String(80), nullable=True)
    sector = db.Column(db.String(80), nullable=True)
    facing = db.Column(db.String(40), nullable=True)
    location = db.Column(db.String(160), nullable=True)
    city = db.Column(db.String(100), nullable=True)
    area_sqft = db.Column(db.Float, nullable=True)
    price = db.Column(db.Float, nullable=False, default=0.0)
    status = db.Column(db.String(40), nullable=False, default="Available", index=True)
    image_url = db.Column(db.String(255), nullable=True)
    description = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=_utcnow, onupdate=_utcnow, nullable=False)

    project = db.relationship("Project", backref=db.backref("properties", lazy="dynamic"))
    images = db.relationship(
        "PropertyImage",
        backref="property",
        lazy="dynamic",
        cascade="all, delete-orphan",
        order_by="PropertyImage.id.desc()",
    )


class PropertyImage(db.Model):
    __tablename__ = "property_images"

    id = db.Column(db.Integer, primary_key=True)
    property_id = db.Column(
        db.Integer,
        db.ForeignKey("properties.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    image_url = db.Column(db.String(255), nullable=False)
    caption = db.Column(db.String(160), nullable=True)
    uploaded_by_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False)


class Lead(db.Model):
    __tablename__ = "leads"

    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(180), nullable=True, index=True)
    phone = db.Column(db.String(25), nullable=True)
    source = db.Column(db.String(60), nullable=True, default="Website")
    status = db.Column(db.String(40), nullable=False, default="New", index=True)
    notes = db.Column(db.Text, nullable=True)
    assigned_to_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    property_id = db.Column(
        db.Integer, db.ForeignKey("properties.id", ondelete="SET NULL"), nullable=True, index=True
    )
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=_utcnow, onupdate=_utcnow, nullable=False)

    assigned_to = db.relationship("User", foreign_keys=[assigned_to_id], backref=db.backref("leads", lazy="dynamic"))
    property = db.relationship("Property", backref=db.backref("leads", lazy="dynamic"))


class Booking(db.Model):
    __tablename__ = "bookings"

    id = db.Column(db.Integer, primary_key=True)
    booking_code = db.Column(db.String(60), unique=True, nullable=True, index=True)
    customer_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    broker_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    property_id = db.Column(
        db.Integer, db.ForeignKey("properties.id", ondelete="CASCADE"), nullable=False, index=True
    )
    booking_amount = db.Column(db.Float, nullable=False, default=0.0)
    status = db.Column(db.String(40), nullable=False, default="Pending", index=True)
    notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=_utcnow, onupdate=_utcnow, nullable=False)

    customer = db.relationship("User", foreign_keys=[customer_id], backref=db.backref("bookings", lazy="dynamic"))
    broker = db.relationship("User", foreign_keys=[broker_id], backref=db.backref("broker_bookings", lazy="dynamic"))
    property = db.relationship("Property", backref=db.backref("bookings", lazy="dynamic"))
    payments = db.relationship("Payment", backref="booking", lazy="dynamic", cascade="all, delete-orphan")


class Payment(db.Model):
    __tablename__ = "payments"

    id = db.Column(db.Integer, primary_key=True)
    booking_id = db.Column(
        db.Integer, db.ForeignKey("bookings.id", ondelete="CASCADE"), nullable=False, index=True
    )
    amount = db.Column(db.Float, nullable=False, default=0.0)
    payment_mode = db.Column(db.String(40), nullable=False, default="UPI")
    reference_no = db.Column(db.String(100), nullable=True)
    status = db.Column(db.String(30), nullable=False, default="Paid")
    recorded_by_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False)


class SiteVisit(db.Model):
    __tablename__ = "site_visits"

    id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    property_id = db.Column(
        db.Integer, db.ForeignKey("properties.id", ondelete="CASCADE"), nullable=False, index=True
    )
    visit_date = db.Column(db.DateTime, nullable=False, index=True)
    status = db.Column(db.String(40), nullable=False, default="Scheduled", index=True)
    notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False)

    customer = db.relationship("User", backref=db.backref("site_visits", lazy="dynamic"))
    property = db.relationship("Property", backref=db.backref("site_visits", lazy="dynamic"))


class Notification(db.Model):
    __tablename__ = "notifications"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title = db.Column(db.String(160), nullable=False)
    message = db.Column(db.Text, nullable=False)
    is_read = db.Column(db.Boolean, nullable=False, default=False, index=True)
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False)

    user = db.relationship(
        "User",
        backref=db.backref("notifications", lazy="dynamic", cascade="all, delete-orphan"),
    )


class EmailLog(db.Model):
    __tablename__ = "email_logs"

    id = db.Column(db.Integer, primary_key=True)
    recipient = db.Column(db.String(180), nullable=False, index=True)
    subject = db.Column(db.String(220), nullable=False)
    status = db.Column(db.String(30), nullable=False, default="Queued")
    error_message = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False)


class AuditLog(db.Model):
    __tablename__ = "audit_logs"

    id = db.Column(db.Integer, primary_key=True)
    actor_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    action = db.Column(db.String(100), nullable=False)
    entity_type = db.Column(db.String(60), nullable=False)
    entity_id = db.Column(db.String(60), nullable=True)
    details = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False)