import os
from flask import Flask, request, session
from sqlalchemy.exc import SQLAlchemyError

from config import Config
from extensions import db
from models import Notification

ALLOWED_FRONTEND_ORIGINS = {
    "http://localhost:5173",
    "http://127.0.0.1:5173",
}


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)
    app.config.setdefault("FRONTEND_URL", os.environ.get("FRONTEND_URL", "http://localhost:5173"))

    upload_folder = app.config.get("UPLOAD_FOLDER")
    if upload_folder:
        os.makedirs(upload_folder, exist_ok=True)

    db.init_app(app)

    from myapplication.routes import (
        auth_bp,
        admin_bp,
        customer_bp,
        property_bp,
    )
    from myapplication.routes.api_auth import api_auth_bp
    from myapplication.routes.api_admin import api_admin_bp
    from myapplication.routes.api_portal import api_portal_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(customer_bp)
    app.register_blueprint(property_bp)
    app.register_blueprint(api_auth_bp)
    app.register_blueprint(api_admin_bp)
    app.register_blueprint(api_portal_bp)

    @app.before_request
    def handle_preflight():
        if request.method == "OPTIONS":
            origin = request.headers.get("Origin", "")
            resp = app.make_response(("", 204))
            if origin in ALLOWED_FRONTEND_ORIGINS:
                resp.headers["Access-Control-Allow-Origin"] = origin
                resp.headers["Access-Control-Allow-Credentials"] = "true"
                resp.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization"
                resp.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, PATCH, DELETE, OPTIONS"
            return resp
        return None

    @app.after_request
    def add_cors_headers(response):
        origin = request.headers.get("Origin", "")
        if origin in ALLOWED_FRONTEND_ORIGINS:
            response.headers["Access-Control-Allow-Origin"] = origin
            response.headers["Access-Control-Allow-Credentials"] = "true"
            response.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization"
            response.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, PATCH, DELETE, OPTIONS"
        return response

    @app.context_processor
    def inject_globals():
        user_id = session.get("user_id")
        unread = 0
        if user_id:
            try:
                unread = Notification.query.filter_by(user_id=user_id, is_read=False).count()
            except SQLAlchemyError:
                db.session.rollback()
                unread = 0
        return {
            "current_role": session.get("role"),
            "current_user_id": user_id,
            "current_user_name": session.get("full_name"),
            "unread_notifications": unread,
            "google_oauth_enabled": bool(
                app.config.get("GOOGLE_CLIENT_ID") and app.config.get("GOOGLE_CLIENT_SECRET")
            ),
        }

    return app