"""Administrator routes: Dashboard, Users, Donors, Requests, Matching, Inventory, History."""

from datetime import date

from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for

from config import BLOOD_GROUPS
from database import db
from database.models import (
    BloodInventory,
    BloodRequest,
    DonationHistory,
    DonorMatch,
    DonorRegistration,
    InventoryHistory,
    User,
    utcnow,
)
from routes.helpers import adjust_inventory, create_notification
from security import admin_required, is_valid_blood_group, parse_iso_date, parse_positive_int

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


@admin_bp.route("/dashboard", methods=["GET"])
@admin_required
def dashboard():
    """Admin dashboard with system statistics and recent pending items."""
    inv_rows = BloodInventory.query.all()
    inv_map = {row.blood_group: row.units_available for row in inv_rows}
    inventory_list = [{"blood_group": bg, "units": inv_map.get(bg, 0)} for bg in BLOOD_GROUPS]

    stats = {
        "total_users": User.query.count(),
        "total_donors": DonorRegistration.query.count(),
        "pending_requests": BloodRequest.query.filter(
            BloodRequest.status.in_(["Pending", "Under Review"])
        ).count(),
        "approved_requests": BloodRequest.query.filter_by(status="Approved").count(),
        "completed_donations": DonorRegistration.query.filter_by(status="Completed").count(),
        "total_inventory_units": sum(item["units"] for item in inventory_list),
    }

    recent_requests = (
        BloodRequest.query.order_by(BloodRequest.created_at.desc()).limit(5).all()
    )
    recent_donations = (
        DonorRegistration.query.order_by(DonorRegistration.created_at.desc()).limit(5).all()
    )

    return render_template(
        "admin/dashboard.html",
        stats=stats,
        inventory_list=inventory_list,
        recent_requests=recent_requests,
        recent_donations=recent_donations,
    )


@admin_bp.route("/users", methods=["GET"])
@admin_required
def manage_users():
    """List and search registered users."""
    query_str = request.args.get("q", "").strip()
    users_query = User.query
    if query_str:
        like_term = f"%{query_str}%"
        users_query = users_query.filter(
            db.or_(
                User.full_name.ilike(like_term),
                User.email.ilike(like_term),
                User.location.ilike(like_term),
            )
        )
    users = users_query.order_by(User.created_at.desc()).all()
    return render_template("admin/users.html", users=users, query_str=query_str)


@admin_bp.route("/users/<int:user_id>/toggle-status", methods=["POST"])
@admin_required
def toggle_user_status(user_id: int):
    """Activate or deactivate a user account."""
    user = db.session.get(User, user_id)
    if not user:
        abort(404)
    user.is_active = not user.is_active
    db.session.commit()
    status_label = "activated" if user.is_active else "deactivated"
    flash(f"User {user.full_name} has been {status_label}.", "success")
    return redirect(url_for("admin.manage_users"))


@admin_bp.route("/donors", methods=["GET"])
@admin_required
def manage_donors():
    """Manage and filter registered donors."""
    blood_group = request.args.get("blood_group", "").strip()
    location = request.args.get("location", "").strip()
    status = request.args.get("status", "").strip()

    donors_query = DonorRegistration.query
    if blood_group and is_valid_blood_group(blood_group):
        donors_query = donors_query.filter_by(blood_group=blood_group)
    if location:
        donors_query = donors_query.filter(DonorRegistration.location.ilike(f"%{location}%"))
    if status:
        donors_query = donors_query.filter_by(status=status)

    donors = donors_query.order_by(DonorRegistration.created_at.desc()).all()
    return render_template(
        "admin/donors.html",
        donors=donors,
        blood_groups=BLOOD_GROUPS,
        filters={"blood_group": blood_group, "location": location, "status": status},
    )


@admin_bp.route("/donations", methods=["GET"])
@admin_required
def donation_registrations():
    """View and verify/schedule/complete/reject blood donation registrations."""
    status_filter = request.args.get("status", "").strip()
    q = DonorRegistration.query
    if status_filter:
        q = q.filter_by(status=status_filter)
    registrations = q.order_by(DonorRegistration.created_at.desc()).all()

    open_requests = (
        BloodRequest.query.filter(
            BloodRequest.status.in_(["Donor Matched", "Approved"])
        )
        .order_by(BloodRequest.created_at.desc())
        .all()
    )
    return render_template(
        "admin/donations.html",
        registrations=registrations,
        status_filter=status_filter,
        open_requests=open_requests,
        today_str=date.today().isoformat(),
    )


@admin_bp.route("/donations/<int:donor_id>/verify", methods=["POST"])
@admin_required
def verify_donation(donor_id: int):
    """Verify a donor registration after checking donor details."""
    reg = db.session.get(DonorRegistration, donor_id)
    if not reg:
        abort(404)
    if reg.status == "Completed":
        flash("Completed donation cannot be reverted to Verified.", "warning")
        return redirect(url_for("admin.donation_registrations"))

    reg.status = "Verified"
    reg.rejection_reason = None
    reg.verified_by_admin_id = session["admin_id"]
    reg.verified_at = utcnow()
    create_notification(
        user_id=reg.user_id,
        title="Donor Registration Verified",
        message=(
            f"Your {reg.blood_group} donor registration (#{reg.id}) has been verified "
            "by the LifeLink administrator."
        ),
        category="success",
    )
    db.session.commit()
    flash(f"Donor registration #{reg.id} ({reg.full_name}) verified.", "success")
    return redirect(url_for("admin.donation_registrations"))


@admin_bp.route("/donations/<int:donor_id>/schedule", methods=["POST"])
@admin_required
def schedule_donation(donor_id: int):
    """Mark a donor registration as Donation Scheduled."""
    reg = db.session.get(DonorRegistration, donor_id)
    if not reg:
        abort(404)
    if reg.status in ("Completed", "Rejected"):
        flash("Cannot schedule a completed or rejected registration.", "warning")
        return redirect(url_for("admin.donation_registrations"))

    reg.status = "Donation Scheduled"
    reg.verified_by_admin_id = session["admin_id"]
    create_notification(
        user_id=reg.user_id,
        title="Blood Donation Scheduled",
        message=(
            f"Your {reg.blood_group} donation (#{reg.id}) is now marked as Donation Scheduled. "
            "Please complete medical screening at the blood bank center."
        ),
        category="info",
    )
    db.session.commit()
    flash(f"Donation #{reg.id} marked as Donation Scheduled.", "success")
    return redirect(url_for("admin.donation_registrations"))


@admin_bp.route("/donations/<int:donor_id>/complete", methods=["POST"])
@admin_required
def complete_donation(donor_id: int):
    """Record actual verified donation, log DonationHistory, and add units to BloodInventory."""
    reg = db.session.get(DonorRegistration, donor_id)
    if not reg:
        abort(404)
    if reg.status == "Completed":
        flash("This donation has already been marked as Completed.", "warning")
        return redirect(url_for("admin.donation_registrations"))
    if reg.status == "Rejected":
        flash("Rejected registrations cannot be marked Completed.", "danger")
        return redirect(url_for("admin.donation_registrations"))

    units = parse_positive_int(request.form.get("units_donated", "1"), minimum=1, maximum=3)
    donation_date = parse_iso_date(request.form.get("donation_date", date.today().isoformat()))
    center_name = request.form.get("center_name", "").strip()
    notes = request.form.get("notes", "").strip()
    linked_request_id = request.form.get("blood_request_id", "").strip()

    if units is None or donation_date is None or len(center_name) < 2:
        flash("Please provide valid units (1-3), donation date, and blood bank center name.", "danger")
        return redirect(url_for("admin.donation_registrations"))

    blood_request_id = None
    if linked_request_id:
        req_id = parse_positive_int(linked_request_id, minimum=1, maximum=999999999)
        if req_id and db.session.get(BloodRequest, req_id):
            blood_request_id = req_id

    reg.status = "Completed"
    reg.verified_by_admin_id = session["admin_id"]
    reg.verified_at = utcnow()

    history = DonationHistory(
        donor_registration_id=reg.id,
        user_id=reg.user_id,
        blood_request_id=blood_request_id,
        blood_group=reg.blood_group,
        units_donated=units,
        donation_date=donation_date,
        center_name=center_name[:180],
        notes=notes or None,
        verified_by_admin_id=session["admin_id"],
    )
    db.session.add(history)

    # Mark approved match(es) for this donor as Completed if linked
    for match in reg.matches:
        if match.status == "Approved" and (
            blood_request_id is None or match.blood_request_id == blood_request_id
        ):
            match.status = "Completed"

    # Inventory updates ONLY after actual verified donation
    adjust_inventory(
        blood_group=reg.blood_group,
        delta_units=units,
        change_type="Addition",
        reference_note=f"Verified donation #{reg.id} by {reg.full_name} at {center_name}",
        admin_id=session["admin_id"],
    )

    create_notification(
        user_id=reg.user_id,
        title="Donation Completed & Verified",
        message=(
            f"Thank you! Your donation of {units} unit(s) of {reg.blood_group} blood at "
            f"{center_name} has been verified and recorded."
        ),
        category="success",
    )
    db.session.commit()
    flash(
        f"Donation #{reg.id} completed! {units} unit(s) of {reg.blood_group} added to inventory.",
        "success",
    )
    return redirect(url_for("admin.donation_registrations"))


@admin_bp.route("/donations/<int:donor_id>/reject", methods=["POST"])
@admin_required
def reject_donation(donor_id: int):
    """Reject a donor registration with a mandatory rejection reason."""
    reg = db.session.get(DonorRegistration, donor_id)
    if not reg:
        abort(404)
    if reg.status == "Completed":
        flash("Completed donations cannot be rejected.", "warning")
        return redirect(url_for("admin.donation_registrations"))

    reason = request.form.get("rejection_reason", "").strip()
    if len(reason) < 3:
        flash("A rejection reason is required (minimum 3 characters).", "danger")
        return redirect(url_for("admin.donation_registrations"))

    reg.status = "Rejected"
    reg.rejection_reason = reason
    reg.verified_by_admin_id = session["admin_id"]
    create_notification(
        user_id=reg.user_id,
        title="Donor Registration Rejected",
        message=f"Your donor registration (#{reg.id}) was rejected. Reason: {reason}",
        category="danger",
    )
    db.session.commit()
    flash(f"Donor registration #{reg.id} rejected with reason recorded.", "info")
    return redirect(url_for("admin.donation_registrations"))


@admin_bp.route("/requests", methods=["GET"])
@admin_required
def blood_requests():
    """View and manage all blood requests."""
    status_filter = request.args.get("status", "").strip()
    q = BloodRequest.query
    if status_filter:
        q = q.filter_by(status=status_filter)
    requests_list = q.order_by(BloodRequest.created_at.desc()).all()
    inv_map = {row.blood_group: row.units_available for row in BloodInventory.query.all()}
    return render_template(
        "admin/requests.html",
        requests_list=requests_list,
        status_filter=status_filter,
        inv_map=inv_map,
    )


@admin_bp.route("/requests/<int:req_id>/review", methods=["POST"])
@admin_required
def mark_request_under_review(req_id: int):
    """Move a blood request to Under Review."""
    blood_req = db.session.get(BloodRequest, req_id)
    if not blood_req:
        abort(404)
    if blood_req.status in ("Fulfilled", "Rejected"):
        flash("Cannot move a fulfilled or rejected request to Under Review.", "warning")
        return redirect(url_for("admin.blood_requests"))

    blood_req.status = "Under Review"
    blood_req.reviewed_by_admin_id = session["admin_id"]
    blood_req.reviewed_at = utcnow()
    create_notification(
        user_id=blood_req.user_id,
        title="Blood Request Under Review",
        message=(
            f"Your {blood_req.required_blood_group} request (#{blood_req.id}) for "
            f"{blood_req.patient_name} is now Under Review."
        ),
        category="info",
    )
    db.session.commit()
    flash(f"Request #{blood_req.id} marked Under Review.", "success")
    return redirect(url_for("admin.blood_requests"))


@admin_bp.route("/requests/<int:req_id>/approve", methods=["POST"])
@admin_required
def approve_request(req_id: int):
    """Approve a blood request WITHOUT deducting inventory."""
    blood_req = db.session.get(BloodRequest, req_id)
    if not blood_req:
        abort(404)
    if blood_req.status in ("Fulfilled", "Rejected"):
        flash("Fulfilled or rejected requests cannot be approved.", "warning")
        return redirect(url_for("admin.blood_requests"))

    blood_req.status = "Approved"
    blood_req.rejection_reason = None
    blood_req.reviewed_by_admin_id = session["admin_id"]
    blood_req.reviewed_at = utcnow()
    create_notification(
        user_id=blood_req.user_id,
        title="Blood Request Approved",
        message=(
            f"Your {blood_req.required_blood_group} blood request (#{blood_req.id}) for "
            f"{blood_req.patient_name} has been approved by the admin."
        ),
        category="success",
    )
    db.session.commit()
    flash(
        f"Request #{blood_req.id} approved. Inventory was NOT deducted (deduct only upon fulfilment).",
        "success",
    )
    return redirect(url_for("admin.blood_requests"))


@admin_bp.route("/requests/<int:req_id>/fulfill", methods=["POST"])
@admin_required
def fulfill_request(req_id: int):
    """Confirm fulfilment of a blood request, optionally deducting units from BloodInventory."""
    blood_req = db.session.get(BloodRequest, req_id)
    if not blood_req:
        abort(404)
    if blood_req.status == "Rejected":
        flash("Rejected requests cannot be fulfilled.", "danger")
        return redirect(url_for("admin.blood_requests"))
    if blood_req.status == "Fulfilled":
        flash("Request is already Fulfilled.", "warning")
        return redirect(url_for("admin.blood_requests"))

    deduct_stock = request.form.get("deduct_stock") == "on"
    if deduct_stock:
        units_to_deduct = parse_positive_int(
            request.form.get("units_fulfilled", str(blood_req.required_units)),
            minimum=1,
            maximum=20,
        )
        if units_to_deduct is None:
            flash("Invalid units specified for inventory deduction.", "danger")
            return redirect(url_for("admin.blood_requests"))
        ok, msg = adjust_inventory(
            blood_group=blood_req.required_blood_group,
            delta_units=-units_to_deduct,
            change_type="Deduction",
            reference_note=f"Fulfilled request #{blood_req.id} for {blood_req.patient_name}",
            admin_id=session["admin_id"],
        )
        if not ok:
            flash(msg, "danger")
            return redirect(url_for("admin.blood_requests"))

    blood_req.status = "Fulfilled"
    blood_req.reviewed_by_admin_id = session["admin_id"]
    blood_req.reviewed_at = utcnow()
    for match in blood_req.matches:
        if match.status == "Approved":
            match.status = "Completed"

    create_notification(
        user_id=blood_req.user_id,
        title="Blood Request Fulfilled",
        message=(
            f"Your {blood_req.required_blood_group} blood request (#{blood_req.id}) for "
            f"{blood_req.patient_name} has been marked as Fulfilled."
        ),
        category="success",
    )
    db.session.commit()
    flash(f"Request #{blood_req.id} marked as Fulfilled.", "success")
    return redirect(url_for("admin.blood_requests"))


@admin_bp.route("/requests/<int:req_id>/reject", methods=["POST"])
@admin_required
def reject_request(req_id: int):
    """Reject a blood request with a mandatory rejection reason."""
    blood_req = db.session.get(BloodRequest, req_id)
    if not blood_req:
        abort(404)
    if blood_req.status == "Fulfilled":
        flash("Fulfilled requests cannot be rejected.", "warning")
        return redirect(url_for("admin.blood_requests"))

    reason = request.form.get("rejection_reason", "").strip()
    if len(reason) < 3:
        flash("A rejection reason is required (minimum 3 characters).", "danger")
        return redirect(url_for("admin.blood_requests"))

    blood_req.status = "Rejected"
    blood_req.rejection_reason = reason
    blood_req.reviewed_by_admin_id = session["admin_id"]
    blood_req.reviewed_at = utcnow()
    create_notification(
        user_id=blood_req.user_id,
        title="Blood Request Rejected",
        message=(
            f"Your blood request (#{blood_req.id}) for {blood_req.patient_name} was rejected. "
            f"Reason: {reason}"
        ),
        category="danger",
    )
    db.session.commit()
    flash(f"Request #{blood_req.id} rejected and reason saved.", "info")
    return redirect(url_for("admin.blood_requests"))


@admin_bp.route("/matching", methods=["GET"])
@admin_required
def donor_matching():
    """Admin Donor Matching Workbench."""
    open_requests = (
        BloodRequest.query.filter(
            BloodRequest.status.in_(["Pending", "Under Review", "Donor Matched", "Approved"])
        )
        .order_by(BloodRequest.created_at.desc())
        .all()
    )

    selected_req_id = parse_positive_int(
        request.args.get("request_id", ""), minimum=1, maximum=999999999
    )
    selected_request = (
        db.session.get(BloodRequest, selected_req_id)
        if selected_req_id
        else (open_requests[0] if open_requests else None)
    )

    blood_group_filter = request.args.get("blood_group", "").strip()
    if not blood_group_filter and selected_request:
        blood_group_filter = selected_request.required_blood_group
    location_filter = request.args.get("location", "").strip()
    only_verified = request.args.get("verified_only") == "1"

    potential_donors = []
    existing_match_donor_ids = set()
    if selected_request:
        existing_match_donor_ids = {
            m.donor_registration_id for m in selected_request.matches
        }
        donors_q = DonorRegistration.query.filter(
            DonorRegistration.status.notin_(["Rejected", "Completed"]),
            DonorRegistration.user_id != selected_request.user_id,
        )
        if blood_group_filter and is_valid_blood_group(blood_group_filter):
            donors_q = donors_q.filter(DonorRegistration.blood_group == blood_group_filter)
        if location_filter:
            donors_q = donors_q.filter(DonorRegistration.location.ilike(f"%{location_filter}%"))
        if only_verified:
            donors_q = donors_q.filter(
                DonorRegistration.status.in_(["Verified", "Matched", "Donation Scheduled"])
            )
        potential_donors = donors_q.order_by(
            DonorRegistration.is_willing.desc(), DonorRegistration.created_at.desc()
        ).all()

    all_matches = DonorMatch.query.order_by(DonorMatch.created_at.desc()).limit(30).all()

    return render_template(
        "admin/matching.html",
        open_requests=open_requests,
        selected_request=selected_request,
        potential_donors=potential_donors,
        existing_match_donor_ids=existing_match_donor_ids,
        all_matches=all_matches,
        blood_groups=BLOOD_GROUPS,
        filters={
            "blood_group": blood_group_filter,
            "location": location_filter,
            "verified_only": only_verified,
        },
    )


@admin_bp.route("/matching/propose", methods=["POST"])
@admin_required
def propose_match():
    """Link a potential donor to a blood request for verification & donor consent."""
    req_id = parse_positive_int(request.form.get("blood_request_id", ""), minimum=1, maximum=999999999)
    donor_id = parse_positive_int(
        request.form.get("donor_registration_id", ""), minimum=1, maximum=999999999
    )
    admin_notes = request.form.get("admin_notes", "").strip()

    blood_req = db.session.get(BloodRequest, req_id) if req_id else None
    donor_reg = db.session.get(DonorRegistration, donor_id) if donor_id else None
    if not blood_req or not donor_reg:
        flash("Valid blood request and donor registration are required.", "danger")
        return redirect(url_for("admin.donor_matching"))

    if donor_reg.user_id == blood_req.user_id:
        flash("A user cannot be matched as a donor to their own blood request.", "danger")
        return redirect(url_for("admin.donor_matching", request_id=blood_req.id))

    if donor_reg.status in ("Rejected", "Completed"):
        flash("Cannot match a rejected or completed donor registration.", "danger")
        return redirect(url_for("admin.donor_matching", request_id=blood_req.id))

    duplicate = DonorMatch.query.filter_by(
        blood_request_id=blood_req.id, donor_registration_id=donor_reg.id
    ).first()
    if duplicate:
        flash("This donor is already linked to the selected blood request.", "warning")
        return redirect(url_for("admin.donor_matching", request_id=blood_req.id))

    match = DonorMatch(
        blood_request_id=blood_req.id,
        donor_registration_id=donor_reg.id,
        matched_by_admin_id=session["admin_id"],
        donor_consented=False,
        status="Pending Consent",
        admin_notes=admin_notes or None,
    )
    db.session.add(match)

    if blood_req.status in ("Pending", "Under Review"):
        blood_req.status = "Donor Matched"
    if donor_reg.status in ("Pending Verification", "Verified"):
        donor_reg.status = "Matched"

    create_notification(
        user_id=donor_reg.user_id,
        title="Potential Donor Match - Consent Needed",
        message=(
            f"You have been matched as a potential {donor_reg.blood_group} donor for a request "
            f"at {blood_req.hospital_name} ({blood_req.hospital_location}). "
            "Please confirm your consent to share your contact info in My Donations."
        ),
        category="info",
    )
    create_notification(
        user_id=blood_req.user_id,
        title="Potential Donor Identified",
        message=(
            f"A potential {donor_reg.blood_group} donor match has been initiated for request "
            f"#{blood_req.id}. Donor contact details will appear once donor consent and admin "
            "approval are complete."
        ),
        category="info",
    )
    db.session.commit()
    flash(
        f"Match #{match.id} created (Pending Consent). Next: confirm donor willingness/consent, then approve match.",
        "success",
    )
    return redirect(url_for("admin.donor_matching", request_id=blood_req.id))


@admin_bp.route("/matching/<int:match_id>/confirm-consent", methods=["POST"])
@admin_required
def confirm_donor_consent(match_id: int):
    """Admin records verified donor willingness & consent after contacting the donor."""
    match = db.session.get(DonorMatch, match_id)
    if not match:
        abort(404)
    if match.status == "Rejected":
        flash("Rejected match cannot be consented.", "warning")
        return redirect(url_for("admin.donor_matching", request_id=match.blood_request_id))

    match.donor_consented = True
    match.consent_updated_at = utcnow()
    db.session.commit()
    flash(
        f"Donor consent recorded for Match #{match.id}. You may now Approve Match to share contact details.",
        "success",
    )
    return redirect(url_for("admin.donor_matching", request_id=match.blood_request_id))


@admin_bp.route("/matching/<int:match_id>/approve", methods=["POST"])
@admin_required
def approve_match(match_id: int):
    """Approve a donor match after donor consent, making donor contact visible to requester."""
    match = db.session.get(DonorMatch, match_id)
    if not match:
        abort(404)
    if match.status == "Rejected":
        flash("Rejected matches cannot be approved.", "danger")
        return redirect(url_for("admin.donor_matching", request_id=match.blood_request_id))
    if not match.donor_consented:
        flash(
            "Donor consent is required before approving the match and exposing contact information.",
            "danger",
        )
        return redirect(url_for("admin.donor_matching", request_id=match.blood_request_id))

    match.status = "Approved"
    match.rejection_reason = None
    match.matched_by_admin_id = session["admin_id"]
    match.approved_at = utcnow()

    if match.blood_request.status in ("Pending", "Under Review", "Donor Matched"):
        match.blood_request.status = "Approved"
        match.blood_request.reviewed_by_admin_id = session["admin_id"]
        match.blood_request.reviewed_at = utcnow()

    if match.donor_registration.status in ("Pending Verification", "Verified"):
        match.donor_registration.status = "Matched"

    create_notification(
        user_id=match.blood_request.user_id,
        title="Donor Match Approved!",
        message=(
            f"Good news! A {match.donor_registration.blood_group} donor match for your request "
            f"(#{match.blood_request_id}) has been verified and approved. "
            "View the donor's contact information in Matched Donors."
        ),
        category="success",
    )
    create_notification(
        user_id=match.donor_registration.user_id,
        title="Donor Match Approved",
        message=(
            f"Your donor match (#{match.id}) for {match.blood_request.hospital_name} has been "
            "approved by the admin. The requester may now contact you."
        ),
        category="success",
    )
    db.session.commit()
    flash(
        f"Match #{match.id} approved! Donor contact info is now visible to the requester.",
        "success",
    )
    return redirect(url_for("admin.donor_matching", request_id=match.blood_request_id))


@admin_bp.route("/matching/<int:match_id>/reject", methods=["POST"])
@admin_required
def reject_match(match_id: int):
    """Reject a donor match with a mandatory rejection reason."""
    match = db.session.get(DonorMatch, match_id)
    if not match:
        abort(404)

    reason = request.form.get("rejection_reason", "").strip()
    if len(reason) < 3:
        flash("A rejection reason is required (minimum 3 characters).", "danger")
        return redirect(url_for("admin.donor_matching", request_id=match.blood_request_id))

    match.status = "Rejected"
    match.rejection_reason = reason
    match.matched_by_admin_id = session["admin_id"]

    create_notification(
        user_id=match.blood_request.user_id,
        title="Donor Match Rejected",
        message=(
            f"A proposed donor match for your request (#{match.blood_request_id}) was rejected. "
            f"Reason: {reason}"
        ),
        category="danger",
    )
    create_notification(
        user_id=match.donor_registration.user_id,
        title="Donor Match Cancelled/Rejected",
        message=f"Donor match #{match.id} was rejected. Reason: {reason}",
        category="warning",
    )
    db.session.commit()
    flash(f"Match #{match.id} rejected and reason saved.", "info")
    return redirect(url_for("admin.donor_matching", request_id=match.blood_request_id))


@admin_bp.route("/inventory", methods=["GET"])
@admin_required
def blood_inventory():
    """Blood Inventory view with all 8 blood groups and stock history."""
    rows = BloodInventory.query.all()
    row_map = {r.blood_group: r for r in rows}
    inventory_items = [row_map.get(bg) for bg in BLOOD_GROUPS]
    history = (
        InventoryHistory.query.order_by(InventoryHistory.created_at.desc()).limit(50).all()
    )
    return render_template(
        "admin/inventory.html",
        inventory_items=inventory_items,
        blood_groups=BLOOD_GROUPS,
        history=history,
    )


@admin_bp.route("/inventory/update", methods=["POST"])
@admin_required
def update_inventory():
    """Add, deduct, or set blood stock with mandatory audit note."""
    blood_group = request.form.get("blood_group", "").strip()
    action_type = request.form.get("action_type", "").strip()
    units = parse_positive_int(request.form.get("units", ""), minimum=1, maximum=500)
    reference_note = request.form.get("reference_note", "").strip()

    if not is_valid_blood_group(blood_group) or action_type not in (
        "Addition",
        "Deduction",
        "Adjustment",
    ):
        flash("Invalid blood group or adjustment type.", "danger")
        return redirect(url_for("admin.blood_inventory"))
    if units is None or len(reference_note) < 3:
        flash("Please enter valid units (1-500) and a reason/reference note.", "danger")
        return redirect(url_for("admin.blood_inventory"))

    if action_type == "Addition":
        delta = units
    elif action_type == "Deduction":
        delta = -units
    else:
        inv = BloodInventory.query.filter_by(blood_group=blood_group).first()
        current = inv.units_available if inv else 0
        delta = units - current

    ok, msg = adjust_inventory(
        blood_group=blood_group,
        delta_units=delta,
        change_type=action_type,
        reference_note=reference_note,
        admin_id=session["admin_id"],
    )
    if not ok:
        flash(msg, "danger")
        return redirect(url_for("admin.blood_inventory"))

    db.session.commit()
    flash(msg, "success")
    return redirect(url_for("admin.blood_inventory"))


@admin_bp.route("/donation-history", methods=["GET"])
@admin_required
def donation_history():
    """View verified completed donation records."""
    blood_group = request.args.get("blood_group", "").strip()
    q = DonationHistory.query
    if blood_group and is_valid_blood_group(blood_group):
        q = q.filter_by(blood_group=blood_group)
    records = q.order_by(DonationHistory.donation_date.desc(), DonationHistory.id.desc()).all()
    return render_template(
        "admin/donation_history.html",
        records=records,
        blood_groups=BLOOD_GROUPS,
        selected_bg=blood_group,
    )


@admin_bp.route("/request-history", methods=["GET"])
@admin_required
def request_history():
    """View blood request history across statuses."""
    status_filter = request.args.get("status", "").strip()
    q = BloodRequest.query
    if status_filter:
        q = q.filter_by(status=status_filter)
    records = q.order_by(BloodRequest.created_at.desc()).all()
    return render_template(
        "admin/request_history.html",
        records=records,
        status_filter=status_filter,
    )
