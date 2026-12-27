import json
import os
from dotenv import load_dotenv
from werkzeug.security import generate_password_hash

from extensions import db
from models import Project, User
from myapplication import create_app

load_dotenv(override=True)

app = create_app()


def _parse_extra_admins() -> list[dict]:
    """
    Optional JSON list in EXTRA_ADMINS_JSON, e.g.:
    [{"full_name":"QA Admin","email":"qa-admin@example.com","password":"ChangeMe!123","mobile":"9000000001"}]
    """
    raw = os.environ.get("EXTRA_ADMINS_JSON", "").strip()
    if not raw:
        return []
    data = json.loads(raw)
    if not isinstance(data, list):
        raise ValueError("EXTRA_ADMINS_JSON must be a JSON array.")
    return data


def _upsert_admin(
    *,
    email: str,
    password: str | None,
    full_name: str,
    mobile: str = "9000000000",
    sync_admin: bool = False,
) -> None:
    normalized_email = email.strip().lower()
    if not normalized_email:
        return

    existing = User.query.filter_by(email=normalized_email).first()
    if not existing:
        if not password:
            print(f"Skipping new admin {normalized_email}: no password provided.")
            return
        user = User(
            full_name=full_name.strip() or "Dream Homes Admin",
            email=normalized_email,
            mobile=mobile.strip() or "9000000000",
            password_hash=generate_password_hash(password),
            role="admin",
            approval_status="approved",
        )
        db.session.add(user)
        print(f"Created admin account: {normalized_email}")
        return

    updated = False
    if existing.role != "admin":
        existing.role = "admin"
        updated = True
    if existing.approval_status != "approved":
        existing.approval_status = "approved"
        updated = True
    if sync_admin:
        if full_name.strip():
            existing.full_name = full_name.strip()
        if password:
            existing.password_hash = generate_password_hash(password)
        updated = True

    if updated:
        print(f"Updated admin account: {normalized_email}")
    else:
        print(f"Admin account already exists: {normalized_email}")


def seed_database() -> None:
    sync_admin = os.environ.get("SYNC_ADMIN", "0").strip().lower() in ("1", "true", "yes")

    primary_email = os.environ.get("ADMIN_EMAIL", "").strip().lower()
    primary_password = os.environ.get("ADMIN_PASSWORD", "")
    primary_name = os.environ.get("ADMIN_NAME", "Dream Homes Admin").strip()
    primary_mobile = os.environ.get("ADMIN_MOBILE", "9000000000").strip()

    try:
        db.create_all()

        if primary_email:
            _upsert_admin(
                email=primary_email,
                password=primary_password or None,
                full_name=primary_name,
                mobile=primary_mobile,
                sync_admin=sync_admin,
            )

        # Optional shared team/QA admin via dedicated env vars
        qa_email = os.environ.get("QA_ADMIN_EMAIL", "apicalsoftsolution@gmail.com").strip().lower()
        qa_password = os.environ.get("QA_ADMIN_PASSWORD", "Apicalsoft@123")
        qa_name = os.environ.get("QA_ADMIN_NAME", "Dream Homes QA Admin").strip()
        qa_mobile = os.environ.get("QA_ADMIN_MOBILE", "9000000001").strip()
        if qa_email:
            _upsert_admin(
                email=qa_email,
                password=qa_password or None,
                full_name=qa_name,
                mobile=qa_mobile,
                sync_admin=sync_admin,
            )

        # Optional additional admins via EXTRA_ADMINS_JSON
        for entry in _parse_extra_admins():
            _upsert_admin(
                email=str(entry.get("email", "")),
                password=entry.get("password"),
                full_name=str(entry.get("full_name", "Dream Homes Admin")),
                mobile=str(entry.get("mobile", "9000000000")),
                sync_admin=sync_admin,
            )

        starter_project = Project.query.filter_by(project_code="DH-100AC").first()
        if not starter_project:
            project = Project(
                project_code="DH-100AC",
                project_name="Dream Homes Township",
                project_type="Township",
                location="Phase 1",
                city="Bhimavaram",
                total_area=100.0,
                area_unit="Acres",
                project_status="Active",
                description="Master real estate township project.",
            )
            db.session.add(project)
            print("Created starter project: Dream Homes Township (DH-100AC)")

        db.session.commit()
        print("Database initialization complete.")
    except Exception:
        db.session.rollback()
        raise


if __name__ == "__main__":
    with app.app_context():
        seed_database()