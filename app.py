"""Main Flask application factory and entry point for LifeLink."""

import os

from flask import Flask, render_template

from config import BLOOD_GROUPS, Config
from database import db
from database.models import BloodInventory
from routes.admin import admin_bp
from routes.auth import auth_bp
from routes.helpers import status_badge_class
from routes.main import main_bp
from routes.user import user_bp
from security import generate_csrf_token, validate_csrf_token


def create_app(config_class=Config) -> Flask:
    """Create and configure the Flask application."""
    app = Flask(__name__)
    app.config.from_object(config_class)

    if app.config.get("FLASK_ENV") == "production" and not app.config.get("SECRET_KEY"):
        raise RuntimeError("SECRET_KEY environment variable must be set in production.")

    db.init_app(app)

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(user_bp)
    app.register_blueprint(admin_bp)

    @app.before_request
    def _protect_csrf():
        validate_csrf_token()

    @app.context_processor
    def _inject_template_helpers():
        return {
            "csrf_token": generate_csrf_token,
            "status_badge_class": status_badge_class,
            "all_blood_groups": BLOOD_GROUPS,
        }

    @app.errorhandler(400)
    def bad_request(error):
        return (
            render_template(
                "error.html",
                code=400,
                title="Bad Request",
                message=getattr(error, "description", "Invalid request."),
            ),
            400,
        )

    @app.errorhandler(403)
    def forbidden(error):
        return (
            render_template(
                "error.html",
                code=403,
                title="Access Denied",
                message="You do not have permission to access this resource.",
            ),
            403,
        )

    @app.errorhandler(404)
    def not_found(error):
        return (
            render_template(
                "error.html",
                code=404,
                title="Page Not Found",
                message="The page or record you requested could not be found.",
            ),
            404,
        )

    @app.errorhandler(500)
    def internal_error(error):
        db.session.rollback()
        return (
            render_template(
                "error.html",
                code=500,
                title="Server Error",
                message="An unexpected error occurred. Please try again.",
            ),
            500,
        )

    return app


def ensure_tables_seeded(app: Flask) -> None:
    """Create tables and seed the 8 blood groups when running in dev/Docker."""
    with app.app_context():
        db.create_all()
        existing = {row.blood_group for row in BloodInventory.query.all()}
        missing = [bg for bg in BLOOD_GROUPS if bg not in existing]
        for bg in missing:
            db.session.add(BloodInventory(blood_group=bg, units_available=0))
        if missing:
            db.session.commit()


app = create_app()

if __name__ == "__main__":
    host = os.environ.get("FLASK_HOST", "127.0.0.1")
    port = int(os.environ.get("FLASK_PORT", "5000"))
    debug = os.environ.get("FLASK_ENV", "development") != "production"
    app.run(host=host, port=port, debug=debug)
