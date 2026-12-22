"""Security helpers: CSRF protection, role-based access control, and input validation."""

from datetime import date, datetime
from functools import wraps
import re
import secrets

from flask import abort, current_app, flash, redirect, request, session, url_for

from config import BLOOD_GROUPS
from database import db
from database.models import Admin, User

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
PHONE_RE = re.compile(r"^[0-9+\-\s()]{7,20}$")


def generate_csrf_token() -> str:
    """Return existing session CSRF token or create a new cryptographically random one."""
    token = session.get("_csrf_token")
    if not token:
        token = secrets.token_urlsafe(32)
        session["_csrf_token"] = token
    return token


def validate_csrf_token() -> None:
    """Validate CSRF token for state-changing HTTP requests."""
    if not current_app.config.get("WTF_CSRF_ENABLED", True):
        return
    if request.method in ("GET", "HEAD", "OPTIONS", "TRACE"):
        return

    session_token = session.get("_csrf_token")
    submitted_token = request.form.get("csrf_token") or request.headers.get("X-CSRFToken")
    if not session_token or not submitted_token or not secrets.compare_digest(
        str(session_token), str(submitted_token)
    ):
        abort(400, description="Invalid or missing CSRF token. Please refresh and try again.")


def user_required(view_func):
    """Ensure the current session belongs to an active authenticated user."""

    @wraps(view_func)
    def wrapped(*args, **kwargs):
        if session.get("role") == "admin":
            abort(403)
        user_id = session.get("user_id")
        if session.get("role") != "user" or not user_id:
            flash("Please log in to access your user dashboard.", "warning")
            return redirect(url_for("auth.user_login"))
        user = db.session.get(User, user_id)
        if not user or not user.is_active:
            session.clear()
            flash("Your account session is no longer active.", "danger")
            return redirect(url_for("auth.user_login"))
        return view_func(*args, **kwargs)

    return wrapped


def admin_required(view_func):
    """Ensure the current session belongs to an active authenticated admin."""

    @wraps(view_func)
    def wrapped(*args, **kwargs):
        if session.get("role") == "user":
            abort(403)
        admin_id = session.get("admin_id")
        if session.get("role") != "admin" or not admin_id:
            flash("Administrator authentication is required.", "warning")
            return redirect(url_for("auth.admin_login"))
        admin = db.session.get(Admin, admin_id)
        if not admin or not admin.is_active:
            session.clear()
            flash("Administrator session is invalid or disabled.", "danger")
            return redirect(url_for("auth.admin_login"))
        return view_func(*args, **kwargs)

    return wrapped


def is_valid_email(value: str) -> bool:
    return bool(value and len(value) <= 180 and EMAIL_RE.match(value.strip()))


def is_valid_phone(value: str) -> bool:
    if not value:
        return False
    cleaned = value.strip()
    digits = re.sub(r"\D", "", cleaned)
    return bool(PHONE_RE.match(cleaned) and 7 <= len(digits) <= 15)


def is_valid_blood_group(value: str) -> bool:
    return value in BLOOD_GROUPS


def parse_positive_int(value: str, minimum: int = 1, maximum: int = 100) -> int | None:
    try:
        parsed = int(str(value).strip())
    except (TypeError, ValueError):
        return None
    if parsed < minimum or parsed > maximum:
        return None
    return parsed


def parse_iso_date(value: str) -> date | None:
    try:
        return datetime.strptime(str(value).strip(), "%Y-%m-%d").date()
    except (TypeError, ValueError):
        return None
