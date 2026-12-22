import os
from dotenv import load_dotenv
from werkzeug.security import generate_password_hash

from extensions import db
from models import Project, User
from myapplication import create_app

load_dotenv(override=True)

app = create_app()


def seed_database() -> None:
    admin_email = os.environ.get("ADMIN_EMAIL", "monicabeeram6991@gmail.com").strip().lower()
    admin_password = os.environ.get("ADMIN_PASSWORD", "Apical@10112026")
    admin_name = os.environ.get("ADMIN_NAME", "Dream Homes Admin Monica").strip()
    sync_admin = os.environ.get("SYNC_ADMIN", "0").strip().lower() in ("1", "true", "yes")

    try:
        db.create_all()

        existing_admin = User.query.filter_by(email=admin_email).first()
        if not existing_admin:
            admin_user = User(
                full_name=admin_name,
                email=admin_email,
                mobile="9000000000",
                password_hash=generate_password_hash(admin_password),
                role="admin",
                approval_status="approved",
            )
            db.session.add(admin_user)
            print(f"Created admin account: {admin_email}")
        else:
            updated = False
            if existing_admin.role != "admin":
                existing_admin.role = "admin"
                updated = True
            if existing_admin.approval_status != "approved":
                existing_admin.approval_status = "approved"
                updated = True
            if sync_admin:
                existing_admin.full_name = admin_name
                existing_admin.password_hash = generate_password_hash(admin_password)
                updated = True
            if updated:
                print(f"Updated existing admin account: {admin_email}")
            else:
                print(f"Admin account already exists: {admin_email}")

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