"""Automated integration tests for LifeLink – Blood Bank Management System."""

import re
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app import create_app, ensure_tables_seeded
from config import TestingConfig
from database import db
from database.models import (
    Admin,
    BloodInventory,
    BloodRequest,
    DonationHistory,
    DonorMatch,
    DonorRegistration,
    User,
)


def _extract_csrf(html: str) -> str:
    match = re.search(r'name="csrf_token"\s+value="([^"]+)"', html)
    assert match is not None, "CSRF token not found in form HTML"
    return match.group(1)


@pytest.fixture()
def app():
    application = create_app(TestingConfig)
    ensure_tables_seeded(application)
    with application.app_context():
        admin = Admin(full_name="Test Admin", email="admin@lifelink.local", is_active=True)
        admin.set_password("AdminPass123!")
        db.session.add(admin)
        db.session.commit()
    yield application
    with application.app_context():
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


def _register_user(client, full_name, email, phone, blood_group, location, password="UserPass123!"):
    page = client.get("/register")
    token = _extract_csrf(page.get_data(as_text=True))
    return client.post(
        "/register",
        data={
            "csrf_token": token,
            "full_name": full_name,
            "email": email,
            "phone": phone,
            "blood_group": blood_group,
            "location": location,
            "password": password,
            "confirm_password": password,
        },
        follow_redirects=True,
    )


def _login_user(client, email, password="UserPass123!"):
    page = client.get("/login")
    token = _extract_csrf(page.get_data(as_text=True))
    return client.post(
        "/login",
        data={"csrf_token": token, "email": email, "password": password},
        follow_redirects=True,
    )


def _login_admin(client, email="admin@lifelink.local", password="AdminPass123!"):
    page = client.get("/admin/login")
    token = _extract_csrf(page.get_data(as_text=True))
    return client.post(
        "/admin/login",
        data={"csrf_token": token, "email": email, "password": password},
        follow_redirects=True,
    )


def test_homepage_and_health_loading(client):
    res = client.get("/")
    assert res.status_code == 200
    body = res.get_data(as_text=True)
    assert "LifeLink" in body
    assert "Donate Blood. Save Lives." in body
    assert "AB-" in body

    health = client.get("/health")
    assert health.status_code == 200
    assert health.get_json()["status"] == "healthy"


def test_user_registration_and_login(client, app):
    res = _register_user(
        client, "Rahul Sharma", "rahul@example.com", "9876543210", "B+", "Bengaluru"
    )
    assert res.status_code == 200
    assert "Registration successful!" in res.get_data(as_text=True)

    login_res = _login_user(client, "rahul@example.com")
    assert login_res.status_code == 200
    assert "Welcome, Rahul Sharma" in login_res.get_data(as_text=True)

    with app.app_context():
        user = User.query.filter_by(email="rahul@example.com").first()
        assert user is not None
        assert user.password_hash != "UserPass123!"


def test_admin_login_and_no_public_admin_signup(client):
    bad = _login_admin(client, password="WrongPassword")
    assert "Invalid administrator credentials." in bad.get_data(as_text=True)

    good = _login_admin(client)
    assert good.status_code == 200
    assert "Administrator Overview" in good.get_data(as_text=True)

    assert client.get("/admin/register").status_code == 404


def test_unauthorized_access_protection_and_csrf(client, app):
    # Unauthenticated redirects
    assert client.get("/dashboard").status_code == 302
    assert client.get("/admin/dashboard").status_code == 302

    # Register two users and verify role/record isolation
    _register_user(client, "Arjun Rao", "arjun@example.com", "9111111111", "B+", "Bengaluru")
    _register_user(client, "Other User", "other@example.com", "9222222222", "O+", "Mysuru")

    _login_user(client, "arjun@example.com")
    # Regular user blocked from admin area with 403
    assert client.get("/admin/dashboard").status_code == 403

    # Arjun submits a blood request
    req_page = client.get("/request-blood")
    token = _extract_csrf(req_page.get_data(as_text=True))
    client.post(
        "/request-blood",
        data={
            "csrf_token": token,
            "patient_name": "Kiran Rao",
            "required_blood_group": "B+",
            "required_units": "2",
            "hospital_name": "City Hospital",
            "hospital_location": "Bengaluru",
            "contact_number": "9111111111",
            "required_date": "2026-12-30",
            "reason": "Surgery transfusion",
        },
        follow_redirects=True,
    )
    with app.app_context():
        arjun_req = BloodRequest.query.filter_by(patient_name="Kiran Rao").first()
        req_id = arjun_req.id

    # Missing CSRF rejected with 400
    assert client.post("/logout", data={}).status_code == 400

    # Log out Arjun and log in Other User -> cannot view Arjun's request detail
    logout_token = _extract_csrf(client.get("/dashboard").get_data(as_text=True))
    client.post("/logout", data={"csrf_token": logout_token}, follow_redirects=True)
    _login_user(client, "other@example.com")
    assert client.get(f"/my-requests/{req_id}").status_code == 403


def test_complete_donor_matching_consent_and_inventory_workflow(client, app):
    # 1. Register Rahul (donor) & Arjun (requester)
    _register_user(client, "Rahul", "rahul@example.com", "9888877777", "B+", "Bengaluru")
    _register_user(client, "Arjun", "arjun@example.com", "9777766666", "O+", "Bengaluru")

    # 2. Rahul submits blood donation registration
    _login_user(client, "rahul@example.com")
    donate_page = client.get("/donate")
    token = _extract_csrf(donate_page.get_data(as_text=True))
    res = client.post(
        "/donate",
        data={
            "csrf_token": token,
            "full_name": "Rahul",
            "age": "26",
            "gender": "Male",
            "blood_group": "B+",
            "phone": "9888877777",
            "email": "rahul@example.com",
            "location": "Bengaluru",
            "availability": "Immediate / Emergency",
            "is_willing": "on",
            "additional_info": "Healthy, no recent illness",
        },
        follow_redirects=True,
    )
    assert "Pending Verification" in res.get_data(as_text=True)

    # Verify inventory was NOT automatically increased upon registration
    with app.app_context():
        b_pos = BloodInventory.query.filter_by(blood_group="B+").first()
        assert b_pos.units_available == 0
        donor_reg = DonorRegistration.query.filter_by(email="rahul@example.com").first()
        assert donor_reg.status == "Pending Verification"
        donor_reg_id = donor_reg.id

    logout_tok = _extract_csrf(client.get("/dashboard").get_data(as_text=True))
    client.post("/logout", data={"csrf_token": logout_tok}, follow_redirects=True)

    # 3. Arjun submits a B+ blood request
    _login_user(client, "arjun@example.com")
    req_page = client.get("/request-blood")
    req_tok = _extract_csrf(req_page.get_data(as_text=True))
    res = client.post(
        "/request-blood",
        data={
            "csrf_token": req_tok,
            "patient_name": "Arjun Patient",
            "required_blood_group": "B+",
            "required_units": "1",
            "hospital_name": "Manipal Hospital",
            "hospital_location": "Bengaluru",
            "contact_number": "9777766666",
            "required_date": "2026-12-28",
            "reason": "Emergency surgery",
        },
        follow_redirects=True,
    )
    assert "Blood request submitted successfully!" in res.get_data(as_text=True)

    with app.app_context():
        blood_req = BloodRequest.query.filter_by(patient_name="Arjun Patient").first()
        req_id = blood_req.id

    logout_tok = _extract_csrf(client.get("/dashboard").get_data(as_text=True))
    client.post("/logout", data={"csrf_token": logout_tok}, follow_redirects=True)

    # 4. Admin verifies donor and proposes match
    _login_admin(client)
    admin_tok = _extract_csrf(client.get("/admin/donations").get_data(as_text=True))
    client.post(f"/admin/donations/{donor_reg_id}/verify", data={"csrf_token": admin_tok})

    match_page = client.get(f"/admin/matching?request_id={req_id}")
    match_html = match_page.get_data(as_text=True)
    assert "Rahul" in match_html
    match_tok = _extract_csrf(match_html)
    client.post(
        "/admin/matching/propose",
        data={
            "csrf_token": match_tok,
            "blood_request_id": str(req_id),
            "donor_registration_id": str(donor_reg_id),
        },
        follow_redirects=True,
    )

    with app.app_context():
        match_obj = DonorMatch.query.filter_by(
            blood_request_id=req_id, donor_registration_id=donor_reg_id
        ).first()
        assert match_obj is not None
        assert match_obj.donor_consented is False
        assert match_obj.can_share_contact is False
        match_id = match_obj.id

    # Admin CANNOT approve match before donor consent
    approve_tok = _extract_csrf(client.get(f"/admin/matching?request_id={req_id}").get_data(as_text=True))
    res = client.post(
        f"/admin/matching/{match_id}/approve",
        data={"csrf_token": approve_tok},
        follow_redirects=True,
    )
    assert "Donor consent is required" in res.get_data(as_text=True)

    # Logout admin, verify Arjun still CANNOT see Rahul's phone number
    admin_out = _extract_csrf(client.get("/admin/dashboard").get_data(as_text=True))
    client.post("/admin/logout", data={"csrf_token": admin_out}, follow_redirects=True)

    _login_user(client, "arjun@example.com")
    assert "9888877777" not in client.get("/matched-donors").get_data(as_text=True)
    logout_tok = _extract_csrf(client.get("/dashboard").get_data(as_text=True))
    client.post("/logout", data={"csrf_token": logout_tok}, follow_redirects=True)

    # 5. Rahul logs in and gives consent, but admin has NOT approved yet -> still hidden from Arjun
    _login_user(client, "rahul@example.com")
    consent_tok = _extract_csrf(client.get("/my-donations").get_data(as_text=True))
    client.post(
        f"/donor-matches/{match_id}/consent",
        data={"csrf_token": consent_tok},
        follow_redirects=True,
    )
    logout_tok = _extract_csrf(client.get("/dashboard").get_data(as_text=True))
    client.post("/logout", data={"csrf_token": logout_tok}, follow_redirects=True)

    _login_user(client, "arjun@example.com")
    assert "9888877777" not in client.get("/matched-donors").get_data(as_text=True)
    logout_tok = _extract_csrf(client.get("/dashboard").get_data(as_text=True))
    client.post("/logout", data={"csrf_token": logout_tok}, follow_redirects=True)

    # 6. Admin approves the match -> NOW Rahul's contact number IS visible to Arjun
    _login_admin(client)
    approve_tok = _extract_csrf(client.get(f"/admin/matching?request_id={req_id}").get_data(as_text=True))
    res = client.post(
        f"/admin/matching/{match_id}/approve",
        data={"csrf_token": approve_tok},
        follow_redirects=True,
    )
    assert "Donor contact info is now visible to the requester." in res.get_data(as_text=True)

    # Admin completes Rahul's donation -> stock increases by 1
    comp_tok = _extract_csrf(client.get("/admin/donations").get_data(as_text=True))
    client.post(
        f"/admin/donations/{donor_reg_id}/complete",
        data={
            "csrf_token": comp_tok,
            "units_donated": "1",
            "donation_date": "2026-12-22",
            "center_name": "LifeLink Main Center",
            "blood_request_id": str(req_id),
        },
        follow_redirects=True,
    )

    with app.app_context():
        b_pos = BloodInventory.query.filter_by(blood_group="B+").first()
        assert b_pos.units_available == 1
        assert DonationHistory.query.count() == 1

    admin_out = _extract_csrf(client.get("/admin/dashboard").get_data(as_text=True))
    client.post("/admin/logout", data={"csrf_token": admin_out}, follow_redirects=True)

    # Arjun checks Matched Donors -> Rahul's phone is now visible
    _login_user(client, "arjun@example.com")
    matched_html = client.get("/matched-donors").get_data(as_text=True)
    assert "Rahul" in matched_html
    assert "9888877777" in matched_html


def test_request_approval_no_deduct_and_rejection_reasons(client, app):
    _register_user(client, "Meera", "meera@example.com", "9666655555", "A+", "Pune")
    _login_user(client, "meera@example.com")

    req_tok = _extract_csrf(client.get("/request-blood").get_data(as_text=True))
    client.post(
        "/request-blood",
        data={
            "csrf_token": req_tok,
            "patient_name": "Patient One",
            "required_blood_group": "A+",
            "required_units": "2",
            "hospital_name": "Ruby Hall",
            "hospital_location": "Pune",
            "contact_number": "9666655555",
            "required_date": "2026-12-29",
            "reason": "Trauma care",
        },
    )
    req_tok2 = _extract_csrf(client.get("/request-blood").get_data(as_text=True))
    client.post(
        "/request-blood",
        data={
            "csrf_token": req_tok2,
            "patient_name": "Patient Two",
            "required_blood_group": "A+",
            "required_units": "1",
            "hospital_name": "Ruby Hall",
            "hospital_location": "Pune",
            "contact_number": "9666655555",
            "required_date": "2026-12-30",
            "reason": "Duplicate test",
        },
    )

    logout_tok = _extract_csrf(client.get("/dashboard").get_data(as_text=True))
    client.post("/logout", data={"csrf_token": logout_tok}, follow_redirects=True)

    with app.app_context():
        inv = BloodInventory.query.filter_by(blood_group="A+").first()
        inv.units_available = 5
        db.session.commit()
        r1 = BloodRequest.query.filter_by(patient_name="Patient One").first().id
        r2 = BloodRequest.query.filter_by(patient_name="Patient Two").first().id

    _login_admin(client)
    tok = _extract_csrf(client.get("/admin/requests").get_data(as_text=True))
    # Approve Patient One -> inventory MUST stay at 5
    client.post(f"/admin/requests/{r1}/approve", data={"csrf_token": tok}, follow_redirects=True)
    with app.app_context():
        assert BloodInventory.query.filter_by(blood_group="A+").first().units_available == 5

    # Reject Patient Two with reason -> saved & visible to Meera
    tok = _extract_csrf(client.get("/admin/requests").get_data(as_text=True))
    client.post(
        f"/admin/requests/{r2}/reject",
        data={"csrf_token": tok, "rejection_reason": "Duplicate hospital request submitted"},
        follow_redirects=True,
    )

    admin_out = _extract_csrf(client.get("/admin/dashboard").get_data(as_text=True))
    client.post("/admin/logout", data={"csrf_token": admin_out}, follow_redirects=True)

    _login_user(client, "meera@example.com")
    my_req_html = client.get("/my-requests").get_data(as_text=True)
    assert "Duplicate hospital request submitted" in my_req_html
