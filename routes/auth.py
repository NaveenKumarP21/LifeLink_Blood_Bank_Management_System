"""Authentication routes for Users and Administrators (completely separated)."""

from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from config import BLOOD_GROUPS
from database import db
from database.models import Admin, User
from routes.helpers import create_notification
from security import is_valid_blood_group, is_valid_email, is_valid_phone

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    """Public registration for regular users (donors & requesters)."""
    if session.get("role") == "user" and session.get("user_id"):
        return redirect(url_for("user.dashboard"))

    form_data = {}
    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        phone = request.form.get("phone", "").strip()
        blood_group = request.form.get("blood_group", "").strip()
        location = request.form.get("location", "").strip()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        form_data = {
            "full_name": full_name,
            "email": email,
            "phone": phone,
            "blood_group": blood_group,
            "location": location,
        }

        errors = []
        if len(full_name) < 2:
            errors.append("Full name must be at least 2 characters.")
        if not is_valid_email(email):
            errors.append("Please enter a valid email address.")
        if not is_valid_phone(phone):
            errors.append("Please enter a valid phone number (7 to 15 digits).")
        if blood_group and not is_valid_blood_group(blood_group):
            errors.append("Please select a valid blood group.")
        if len(password) < 8:
            errors.append("Password must be at least 8 characters long.")
        if password != confirm_password:
            errors.append("Passwords do not match.")
        if User.query.filter_by(email=email).first():
            errors.append("An account with this email already exists.")

        if errors:
            for err in errors:
                flash(err, "danger")
            return render_template("auth/register.html", blood_groups=BLOOD_GROUPS, form=form_data)

        new_user = User(
            full_name=full_name[:120],
            email=email[:180],
            phone=phone[:20],
            blood_group=blood_group or None,
            location=location[:150] or None,
            is_active=True,
        )
        new_user.set_password(password)
        db.session.add(new_user)
        db.session.flush()

        create_notification(
            user_id=new_user.id,
            title="Welcome to LifeLink",
            message=(
                "Your LifeLink account is ready. You can now register as a blood donor "
                "or submit a blood request from your dashboard."
            ),
            category="success",
        )
        db.session.commit()

        flash("Registration successful! Please log in with your email and password.", "success")
        return redirect(url_for("auth.user_login"))

    return render_template("auth/register.html", blood_groups=BLOOD_GROUPS, form=form_data)


@auth_bp.route("/login", methods=["GET", "POST"])
def user_login():
    """Dedicated User Login page."""
    if session.get("role") == "user" and session.get("user_id"):
        return redirect(url_for("user.dashboard"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        user = User.query.filter_by(email=email).first()
        if not user or not user.check_password(password):
            flash("Invalid email or password.", "danger")
            return render_template("auth/user_login.html", email=email)

        if not user.is_active:
            flash("Your account has been deactivated. Please contact the blood bank admin.", "danger")
            return render_template("auth/user_login.html", email=email)

        csrf_token = session.get("_csrf_token")
        session.clear()
        if csrf_token:
            session["_csrf_token"] = csrf_token
        session.permanent = True
        session["role"] = "user"
        session["user_id"] = user.id
        session["user_name"] = user.full_name

        flash(f"Welcome back, {user.full_name}!", "success")
        return redirect(url_for("user.dashboard"))

    return render_template("auth/user_login.html", email="")


@auth_bp.route("/logout", methods=["GET", "POST"])
def logout():
    """Log out the current user."""
    session.clear()
    flash("You have been logged out securely.", "info")
    return redirect(url_for("main.index"))


@auth_bp.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    """Dedicated Admin Login page (no public admin registration)."""
    if session.get("role") == "admin" and session.get("admin_id"):
        return redirect(url_for("admin.dashboard"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        admin = Admin.query.filter_by(email=email).first()
        if not admin or not admin.check_password(password):
            flash("Invalid administrator credentials.", "danger")
            return render_template("auth/admin_login.html", email=email)

        if not admin.is_active:
            flash("This administrator account is disabled.", "danger")
            return render_template("auth/admin_login.html", email=email)

        csrf_token = session.get("_csrf_token")
        session.clear()
        if csrf_token:
            session["_csrf_token"] = csrf_token
        session.permanent = True
        session["role"] = "admin"
        session["admin_id"] = admin.id
        session["admin_name"] = admin.full_name

        flash(f"Signed in as Administrator: {admin.full_name}", "success")
        return redirect(url_for("admin.dashboard"))

    return render_template("auth/admin_login.html", email="")


@auth_bp.route("/admin/logout", methods=["GET", "POST"])
def admin_logout():
    """Log out the current administrator."""
    session.clear()
    flash("Administrator session ended.", "info")
    return redirect(url_for("auth.admin_login"))
