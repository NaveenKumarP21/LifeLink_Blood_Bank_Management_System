"""SQLAlchemy ORM models for LifeLink Blood Bank Management System."""

from datetime import datetime, timezone
from werkzeug.security import check_password_hash, generate_password_hash

from database import db


def utcnow() -> datetime:
    """Return naive UTC datetime compatible with MariaDB DATETIME columns."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Admin(db.Model):
    __tablename__ = "admins"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    full_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(180), nullable=False, unique=True, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    def set_password(self, raw_password: str) -> None:
        self.password_hash = generate_password_hash(raw_password)

    def check_password(self, raw_password: str) -> bool:
        return check_password_hash(self.password_hash, raw_password)


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    full_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(180), nullable=False, unique=True, index=True)
    phone = db.Column(db.String(20), nullable=False)
    blood_group = db.Column(db.String(5), nullable=True)
    location = db.Column(db.String(150), nullable=True)
    password_hash = db.Column(db.String(255), nullable=False)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    donor_registrations = db.relationship(
        "DonorRegistration", back_populates="user", cascade="all, delete-orphan"
    )
    blood_requests = db.relationship(
        "BloodRequest", back_populates="user", cascade="all, delete-orphan"
    )
    notifications = db.relationship(
        "Notification",
        back_populates="user",
        cascade="all, delete-orphan",
        order_by="Notification.created_at.desc()",
    )
    donation_history = db.relationship(
        "DonationHistory", back_populates="user", cascade="all, delete-orphan"
    )

    def set_password(self, raw_password: str) -> None:
        self.password_hash = generate_password_hash(raw_password)

    def check_password(self, raw_password: str) -> bool:
        return check_password_hash(self.password_hash, raw_password)


class DonorRegistration(db.Model):
    __tablename__ = "donor_registrations"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    full_name = db.Column(db.String(120), nullable=False)
    age = db.Column(db.Integer, nullable=False)
    gender = db.Column(db.String(20), nullable=True)
    blood_group = db.Column(db.String(5), nullable=False, index=True)
    phone = db.Column(db.String(20), nullable=False)
    email = db.Column(db.String(180), nullable=False)
    location = db.Column(db.String(150), nullable=False)
    availability = db.Column(db.String(120), nullable=False)
    is_willing = db.Column(db.Boolean, nullable=False, default=True)
    additional_info = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(40), nullable=False, default="Pending Verification", index=True)
    rejection_reason = db.Column(db.Text, nullable=True)
    verified_by_admin_id = db.Column(
        db.Integer, db.ForeignKey("admins.id", ondelete="SET NULL"), nullable=True
    )
    verified_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    user = db.relationship("User", back_populates="donor_registrations")
    verified_by_admin = db.relationship("Admin")
    matches = db.relationship(
        "DonorMatch", back_populates="donor_registration", cascade="all, delete-orphan"
    )
    donation_records = db.relationship(
        "DonationHistory", back_populates="donor_registration", cascade="all, delete-orphan"
    )


class BloodRequest(db.Model):
    __tablename__ = "blood_requests"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    patient_name = db.Column(db.String(120), nullable=False)
    required_blood_group = db.Column(db.String(5), nullable=False, index=True)
    required_units = db.Column(db.Integer, nullable=False)
    hospital_name = db.Column(db.String(180), nullable=False)
    hospital_location = db.Column(db.String(150), nullable=False)
    contact_number = db.Column(db.String(20), nullable=False)
    required_date = db.Column(db.Date, nullable=False)
    reason = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(40), nullable=False, default="Pending", index=True)
    rejection_reason = db.Column(db.Text, nullable=True)
    reviewed_by_admin_id = db.Column(
        db.Integer, db.ForeignKey("admins.id", ondelete="SET NULL"), nullable=True
    )
    reviewed_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    user = db.relationship("User", back_populates="blood_requests")
    reviewed_by_admin = db.relationship("Admin")
    matches = db.relationship(
        "DonorMatch", back_populates="blood_request", cascade="all, delete-orphan"
    )


class DonorMatch(db.Model):
    __tablename__ = "donor_matches"
    __table_args__ = (
        db.UniqueConstraint("blood_request_id", "donor_registration_id", name="uq_request_donor"),
    )

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    blood_request_id = db.Column(
        db.Integer, db.ForeignKey("blood_requests.id", ondelete="CASCADE"), nullable=False
    )
    donor_registration_id = db.Column(
        db.Integer, db.ForeignKey("donor_registrations.id", ondelete="CASCADE"), nullable=False
    )
    matched_by_admin_id = db.Column(
        db.Integer, db.ForeignKey("admins.id", ondelete="SET NULL"), nullable=True
    )
    donor_consented = db.Column(db.Boolean, nullable=False, default=False)
    consent_updated_at = db.Column(db.DateTime, nullable=True)
    status = db.Column(db.String(40), nullable=False, default="Pending Consent")
    admin_notes = db.Column(db.Text, nullable=True)
    rejection_reason = db.Column(db.Text, nullable=True)
    approved_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    blood_request = db.relationship("BloodRequest", back_populates="matches")
    donor_registration = db.relationship("DonorRegistration", back_populates="matches")
    matched_by_admin = db.relationship("Admin")

    @property
    def can_share_contact(self) -> bool:
        """Donor contact info is visible ONLY after admin approval AND donor consent."""
        return self.status in ("Approved", "Completed") and bool(self.donor_consented)


class BloodInventory(db.Model):
    __tablename__ = "blood_inventory"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    blood_group = db.Column(db.String(5), nullable=False, unique=True)
    units_available = db.Column(db.Integer, nullable=False, default=0)
    last_updated_by_admin_id = db.Column(
        db.Integer, db.ForeignKey("admins.id", ondelete="SET NULL"), nullable=True
    )
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    last_updated_by_admin = db.relationship("Admin")


class DonationHistory(db.Model):
    __tablename__ = "donation_history"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    donor_registration_id = db.Column(
        db.Integer, db.ForeignKey("donor_registrations.id", ondelete="CASCADE"), nullable=False
    )
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    blood_request_id = db.Column(
        db.Integer, db.ForeignKey("blood_requests.id", ondelete="SET NULL"), nullable=True
    )
    blood_group = db.Column(db.String(5), nullable=False)
    units_donated = db.Column(db.Integer, nullable=False, default=1)
    donation_date = db.Column(db.Date, nullable=False)
    center_name = db.Column(db.String(180), nullable=False)
    notes = db.Column(db.Text, nullable=True)
    verified_by_admin_id = db.Column(
        db.Integer, db.ForeignKey("admins.id", ondelete="SET NULL"), nullable=True
    )
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    donor_registration = db.relationship("DonorRegistration", back_populates="donation_records")
    user = db.relationship("User", back_populates="donation_history")
    blood_request = db.relationship("BloodRequest")
    verified_by_admin = db.relationship("Admin")


class InventoryHistory(db.Model):
    __tablename__ = "inventory_history"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    blood_group = db.Column(db.String(5), nullable=False)
    change_type = db.Column(db.String(30), nullable=False)
    units_changed = db.Column(db.Integer, nullable=False)
    units_after = db.Column(db.Integer, nullable=False)
    reference_note = db.Column(db.String(255), nullable=False)
    admin_id = db.Column(
        db.Integer, db.ForeignKey("admins.id", ondelete="SET NULL"), nullable=True
    )
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    admin = db.relationship("Admin")


class Notification(db.Model):
    __tablename__ = "notifications"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    title = db.Column(db.String(150), nullable=False)
    message = db.Column(db.Text, nullable=False)
    category = db.Column(db.String(50), nullable=False, default="info")
    is_read = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    user = db.relationship("User", back_populates="notifications")


class ContactMessage(db.Model):
    __tablename__ = "contact_messages"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(180), nullable=False)
    subject = db.Column(db.String(180), nullable=False)
    message = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
