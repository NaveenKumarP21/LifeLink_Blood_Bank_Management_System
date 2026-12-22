"""Authenticated User routes: Dashboard, Donate Blood, Request Blood, Matches, Notifications."""

from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for

from config import BLOOD_GROUPS
from database import db
from database.models import (
    BloodRequest,
    DonationHistory,
    DonorMatch,
    DonorRegistration,
    Notification,
    User,
    utcnow,
)
from routes.helpers import create_notification
from security import (
    is_valid_blood_group,
    is_valid_email,
    is_valid_phone,
    parse_iso_date,
    parse_positive_int,
    user_required,
)

user_bp = Blueprint("user", __name__)


def _current_user() -> User:
    return db.session.get(User, session["user_id"])


@user_bp.route("/dashboard", methods=["GET"])
@user_required
def dashboard():
    """Render the User Dashboard with profile, stats, consent prompts, and notifications."""
    user = _current_user()
    my_donations = (
        DonorRegistration.query.filter_by(user_id=user.id)
        .order_by(DonorRegistration.created_at.desc())
        .all()
    )
    my_requests = (
        BloodRequest.query.filter_by(user_id=user.id)
        .order_by(BloodRequest.created_at.desc())
        .all()
    )
    unread_notifications = (
        Notification.query.filter_by(user_id=user.id, is_read=False)
        .order_by(Notification.created_at.desc())
        .limit(5)
        .all()
    )

    # Matches waiting for this user (as a donor) to grant or review contact consent
    donor_reg_ids = [d.id for d in my_donations]
    pending_donor_consents = []
    if donor_reg_ids:
        pending_donor_consents = (
            DonorMatch.query.filter(
                DonorMatch.donor_registration_id.in_(donor_reg_ids),
                DonorMatch.status == "Pending Consent",
                DonorMatch.donor_consented.is_(False),
            )
            .order_by(DonorMatch.created_at.desc())
            .all()
        )

    # Approved & consented matches visible to this user as a requester
    approved_matches_count = 0
    for req in my_requests:
        approved_matches_count += sum(1 for m in req.matches if m.can_share_contact)

    stats = {
        "donations_count": len(my_donations),
        "requests_count": len(my_requests),
        "approved_matches": approved_matches_count,
        "unread_notifications": Notification.query.filter_by(
            user_id=user.id, is_read=False
        ).count(),
    }

    return render_template(
        "user/dashboard.html",
        user=user,
        blood_groups=BLOOD_GROUPS,
        stats=stats,
        recent_donations=my_donations[:3],
        recent_requests=my_requests[:3],
        unread_notifications=unread_notifications,
        pending_donor_consents=pending_donor_consents,
    )


@user_bp.route("/profile/update", methods=["POST"])
@user_required
def update_profile():
    """Update logged-in user's profile details."""
    user = _current_user()
    full_name = request.form.get("full_name", "").strip()
    phone = request.form.get("phone", "").strip()
    blood_group = request.form.get("blood_group", "").strip()
    location = request.form.get("location", "").strip()

    if len(full_name) < 2 or not is_valid_phone(phone):
        flash("Please provide a valid full name and phone number.", "danger")
        return redirect(url_for("user.dashboard"))
    if blood_group and not is_valid_blood_group(blood_group):
        flash("Please select a valid blood group.", "danger")
        return redirect(url_for("user.dashboard"))

    user.full_name = full_name[:120]
    user.phone = phone[:20]
    user.blood_group = blood_group or None
    user.location = location[:150] or None
    session["user_name"] = user.full_name
    db.session.commit()

    flash("Profile updated successfully.", "success")
    return redirect(url_for("user.dashboard"))


@user_bp.route("/donate", methods=["GET", "POST"])
@user_required
def donate():
    """Blood Donation Registration page."""
    user = _current_user()
    form_data = {
        "full_name": user.full_name,
        "phone": user.phone,
        "email": user.email,
        "blood_group": user.blood_group or "",
        "location": user.location or "",
    }

    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        age_raw = request.form.get("age", "")
        gender = request.form.get("gender", "").strip()
        blood_group = request.form.get("blood_group", "").strip()
        phone = request.form.get("phone", "").strip()
        email = request.form.get("email", "").strip().lower()
        location = request.form.get("location", "").strip()
        availability = request.form.get("availability", "").strip()
        is_willing = request.form.get("is_willing") == "on"
        additional_info = request.form.get("additional_info", "").strip()

        form_data = {
            "full_name": full_name,
            "age": age_raw,
            "gender": gender,
            "blood_group": blood_group,
            "phone": phone,
            "email": email,
            "location": location,
            "availability": availability,
            "is_willing": is_willing,
            "additional_info": additional_info,
        }

        age = parse_positive_int(age_raw, minimum=18, maximum=65)
        errors = []
        if len(full_name) < 2:
            errors.append("Full name is required.")
        if age is None:
            errors.append("Donor age must be between 18 and 65 years.")
        if not is_valid_blood_group(blood_group):
            errors.append("Please select a valid blood group.")
        if not is_valid_phone(phone):
            errors.append("Please enter a valid contact phone number.")
        if not is_valid_email(email):
            errors.append("Please enter a valid email address.")
        if len(location) < 2:
            errors.append("Please enter your city/location.")
        if not availability:
            errors.append("Please specify your availability to donate.")

        # Prevent duplicate active pending/verified registration for the same user & blood group
        existing_active = DonorRegistration.query.filter(
            DonorRegistration.user_id == user.id,
            DonorRegistration.status.in_(["Pending Verification", "Verified", "Matched", "Donation Scheduled"]),
        ).first()
        if existing_active:
            errors.append(
                f"You already have an active donor registration (#{existing_active.id}, "
                f"status: {existing_active.status})."
            )

        if errors:
            for err in errors:
                flash(err, "danger")
            return render_template("user/donate.html", blood_groups=BLOOD_GROUPS, form=form_data)

        reg = DonorRegistration(
            user_id=user.id,
            full_name=full_name[:120],
            age=age,
            gender=gender[:20] or None,
            blood_group=blood_group,
            phone=phone[:20],
            email=email[:180],
            location=location[:150],
            availability=availability[:120],
            is_willing=is_willing,
            additional_info=additional_info or None,
            status="Pending Verification",
        )
        db.session.add(reg)
        create_notification(
            user_id=user.id,
            title="Donor Registration Submitted",
            message=(
                f"Thank you for registering as a {blood_group} donor. "
                "Your registration is currently Pending Verification by our blood bank admin."
            ),
            category="info",
        )
        db.session.commit()

        flash(
            "Blood donation registration submitted! Status: Pending Verification.",
            "success",
        )
        return redirect(url_for("user.my_donations"))

    return render_template("user/donate.html", blood_groups=BLOOD_GROUPS, form=form_data)


@user_bp.route("/request-blood", methods=["GET", "POST"])
@user_required
def request_blood():
    """Blood Request submission page."""
    user = _current_user()
    form_data = {"contact_number": user.phone}

    if request.method == "POST":
        patient_name = request.form.get("patient_name", "").strip()
        required_blood_group = request.form.get("required_blood_group", "").strip()
        required_units_raw = request.form.get("required_units", "")
        hospital_name = request.form.get("hospital_name", "").strip()
        hospital_location = request.form.get("hospital_location", "").strip()
        contact_number = request.form.get("contact_number", "").strip()
        required_date_raw = request.form.get("required_date", "").strip()
        reason = request.form.get("reason", "").strip()

        form_data = {
            "patient_name": patient_name,
            "required_blood_group": required_blood_group,
            "required_units": required_units_raw,
            "hospital_name": hospital_name,
            "hospital_location": hospital_location,
            "contact_number": contact_number,
            "required_date": required_date_raw,
            "reason": reason,
        }

        units = parse_positive_int(required_units_raw, minimum=1, maximum=20)
        req_date = parse_iso_date(required_date_raw)

        errors = []
        if len(patient_name) < 2:
            errors.append("Patient name is required.")
        if not is_valid_blood_group(required_blood_group):
            errors.append("Please select a valid required blood group.")
        if units is None:
            errors.append("Required units must be between 1 and 20.")
        if len(hospital_name) < 2 or len(hospital_location) < 2:
            errors.append("Hospital name and location are required.")
        if not is_valid_phone(contact_number):
            errors.append("Please provide a valid contact number.")
        if req_date is None:
            errors.append("Please select a valid required date (YYYY-MM-DD).")
        if len(reason) < 5:
            errors.append("Please describe the medical reason for the blood request.")

        if errors:
            for err in errors:
                flash(err, "danger")
            return render_template(
                "user/request_blood.html", blood_groups=BLOOD_GROUPS, form=form_data
            )

        blood_req = BloodRequest(
            user_id=user.id,
            patient_name=patient_name[:120],
            required_blood_group=required_blood_group,
            required_units=units,
            hospital_name=hospital_name[:180],
            hospital_location=hospital_location[:150],
            contact_number=contact_number[:20],
            required_date=req_date,
            reason=reason,
            status="Pending",
        )
        db.session.add(blood_req)
        create_notification(
            user_id=user.id,
            title="Blood Request Submitted",
            message=(
                f"Your request for {units} unit(s) of {required_blood_group} blood for "
                f"{patient_name} has been received (Status: Pending)."
            ),
            category="info",
        )
        db.session.commit()

        flash("Blood request submitted successfully! Status: Pending.", "success")
        return redirect(url_for("user.my_requests"))

    return render_template(
        "user/request_blood.html", blood_groups=BLOOD_GROUPS, form=form_data
    )


@user_bp.route("/my-donations", methods=["GET"])
@user_required
def my_donations():
    """Show the user's donation registrations, incoming match consent requests, and history."""
    user = _current_user()
    donations = (
        DonorRegistration.query.filter_by(user_id=user.id)
        .order_by(DonorRegistration.created_at.desc())
        .all()
    )
    donation_ids = [d.id for d in donations]
    donor_matches = []
    if donation_ids:
        donor_matches = (
            DonorMatch.query.filter(DonorMatch.donor_registration_id.in_(donation_ids))
            .order_by(DonorMatch.created_at.desc())
            .all()
        )
    history = (
        DonationHistory.query.filter_by(user_id=user.id)
        .order_by(DonationHistory.donation_date.desc())
        .all()
    )
    return render_template(
        "user/my_donations.html",
        donations=donations,
        donor_matches=donor_matches,
        history=history,
    )


@user_bp.route("/my-donations/<int:donor_id>/toggle-willing", methods=["POST"])
@user_required
def toggle_willingness(donor_id: int):
    """Allow a donor to update their current willingness to donate."""
    reg = db.session.get(DonorRegistration, donor_id)
    if not reg or reg.user_id != session["user_id"]:
        abort(403)
    if reg.status in ("Completed", "Rejected"):
        flash("Cannot change willingness on a completed or rejected registration.", "warning")
        return redirect(url_for("user.my_donations"))

    reg.is_willing = not reg.is_willing
    db.session.commit()
    state = "willing to donate" if reg.is_willing else "currently unavailable"
    flash(f"Donation registration #{reg.id} updated: {state}.", "success")
    return redirect(url_for("user.my_donations"))


@user_bp.route("/donor-matches/<int:match_id>/consent", methods=["POST"])
@user_required
def give_donor_consent(match_id: int):
    """Allow the matched donor to consent to sharing contact details with the requester."""
    match = db.session.get(DonorMatch, match_id)
    if not match or match.donor_registration.user_id != session["user_id"]:
        abort(403)
    if match.status == "Rejected":
        flash("This match was rejected and cannot be consented.", "warning")
        return redirect(url_for("user.my_donations"))

    match.donor_consented = True
    match.consent_updated_at = utcnow()
    db.session.commit()
    flash(
        "Thank you for confirming consent! Your contact details will be shared only after admin approval.",
        "success",
    )
    return redirect(url_for("user.my_donations"))


@user_bp.route("/donor-matches/<int:match_id>/decline", methods=["POST"])
@user_required
def decline_donor_match(match_id: int):
    """Allow the matched donor to decline a proposed match."""
    match = db.session.get(DonorMatch, match_id)
    if not match or match.donor_registration.user_id != session["user_id"]:
        abort(403)

    reason = request.form.get("reason", "").strip() or "Donor declined match availability."
    match.donor_consented = False
    match.consent_updated_at = utcnow()
    match.status = "Rejected"
    match.rejection_reason = reason
    db.session.commit()
    flash("You have declined this match request.", "info")
    return redirect(url_for("user.my_donations"))


@user_bp.route("/my-requests", methods=["GET"])
@user_required
def my_requests():
    """Show only the logged-in user's blood requests."""
    requests_list = (
        BloodRequest.query.filter_by(user_id=session["user_id"])
        .order_by(BloodRequest.created_at.desc())
        .all()
    )
    return render_template("user/my_requests.html", requests_list=requests_list)


@user_bp.route("/my-requests/<int:request_id>", methods=["GET"])
@user_required
def request_detail(request_id: int):
    """Detailed view for a single user blood request (strict ownership check)."""
    blood_req = db.session.get(BloodRequest, request_id)
    if not blood_req:
        abort(404)
    if blood_req.user_id != session["user_id"]:
        abort(403)
    return render_template("user/request_detail.html", blood_req=blood_req)


@user_bp.route("/matched-donors", methods=["GET"])
@user_required
def matched_donors():
    """Display approved & consented matched donors for the logged-in user's requests."""
    user_requests = (
        BloodRequest.query.filter_by(user_id=session["user_id"])
        .order_by(BloodRequest.created_at.desc())
        .all()
    )
    return render_template("user/matched_donors.html", user_requests=user_requests)


@user_bp.route("/notifications", methods=["GET"])
@user_required
def notifications():
    """Show all notifications for the logged-in user."""
    items = (
        Notification.query.filter_by(user_id=session["user_id"])
        .order_by(Notification.created_at.desc())
        .all()
    )
    return render_template("user/notifications.html", notifications=items)


@user_bp.route("/notifications/<int:notif_id>/read", methods=["POST"])
@user_required
def mark_notification_read(notif_id: int):
    """Mark a single notification as read (ownership enforced)."""
    notif = db.session.get(Notification, notif_id)
    if not notif or notif.user_id != session["user_id"]:
        abort(403)
    notif.is_read = True
    db.session.commit()
    return redirect(url_for("user.notifications"))


@user_bp.route("/notifications/read-all", methods=["POST"])
@user_required
def mark_all_notifications_read():
    """Mark all notifications for the logged-in user as read."""
    Notification.query.filter_by(user_id=session["user_id"], is_read=False).update(
        {"is_read": True}
    )
    db.session.commit()
    flash("All notifications marked as read.", "success")
    return redirect(url_for("user.notifications"))
