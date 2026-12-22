"""Public routes: Homepage, Contact form, and Health check."""

from flask import Blueprint, flash, jsonify, redirect, render_template, request, url_for
from sqlalchemy import text

from config import BLOOD_GROUPS
from database import db
from database.models import BloodInventory, BloodRequest, ContactMessage, DonationHistory, DonorRegistration
from security import is_valid_email

main_bp = Blueprint("main", __name__)


@main_bp.route("/", methods=["GET"])
def index():
    """Render the LifeLink landing page with live blood availability summary."""
    inventory_rows = BloodInventory.query.all()
    inv_map = {row.blood_group: row.units_available for row in inventory_rows}
    inventory_summary = [
        {"blood_group": bg, "units": inv_map.get(bg, 0)} for bg in BLOOD_GROUPS
    ]

    stats = {
        "total_donors": DonorRegistration.query.filter(
            DonorRegistration.status != "Rejected"
        ).count(),
        "completed_donations": DonationHistory.query.count(),
        "fulfilled_requests": BloodRequest.query.filter_by(status="Fulfilled").count(),
        "total_units": sum(item["units"] for item in inventory_summary),
    }
    return render_template(
        "index.html",
        inventory_summary=inventory_summary,
        stats=stats,
    )


@main_bp.route("/contact", methods=["POST"])
def contact():
    """Persist contact inquiry submitted from the homepage contact section."""
    name = request.form.get("name", "").strip()
    email = request.form.get("email", "").strip().lower()
    subject = request.form.get("subject", "").strip()
    message = request.form.get("message", "").strip()

    if not name or not is_valid_email(email) or not subject or len(message) < 10:
        flash(
            "Please provide your name, a valid email, a subject, and a message (at least 10 characters).",
            "danger",
        )
        return redirect(url_for("main.index") + "#contact")

    msg = ContactMessage(
        name=name[:120],
        email=email[:180],
        subject=subject[:180],
        message=message,
    )
    db.session.add(msg)
    db.session.commit()
    flash("Thank you for contacting LifeLink! Our team will respond shortly.", "success")
    return redirect(url_for("main.index") + "#contact")


@main_bp.route("/health", methods=["GET"])
def health():
    """Health check endpoint for Docker, Render, and monitoring."""
    try:
        db.session.execute(text("SELECT 1"))
        db_status = "connected"
    except Exception as exc:  # pragma: no cover
        return jsonify({"status": "unhealthy", "database": str(exc)}), 500
    return jsonify({"status": "healthy", "database": db_status}), 200
