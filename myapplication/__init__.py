
import os

from flask import Flask, session
from sqlalchemy.exc import SQLAlchemyError

from config import Config
from extensions import db
from models import Notification


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    upload_folder = app.config.get("UPLOAD_FOLDER")
    if upload_folder:
        os.makedirs(upload_folder, exist_ok=True)

    db.init_app(app)

    from myapplication.routes import (
        auth_bp,
        admin_bp,
        customer_bp,
        property_bp,
        api_bp,
    )

    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(customer_bp)
    app.register_blueprint(property_bp)
    app.register_blueprint(api_bp)

    @app.context_processor
    def inject_globals():
        user_id = session.get("user_id")
        unread = 0

        if user_id:
            try:
                unread = Notification.query.filter_by(
                    user_id=user_id,
                    is_read=False,
                ).count()
            except SQLAlchemyError:
                db.session.rollback()
                unread = 0

        return {
            "current_role": session.get("role"),
            "current_user_id": user_id,
            "current_user_name": session.get("full_name"),
            "unread_notifications": unread,
            "google_oauth_enabled": bool(
                app.config.get("GOOGLE_CLIENT_ID")
                and app.config.get("GOOGLE_CLIENT_SECRET")
            ),
        }

    return app
