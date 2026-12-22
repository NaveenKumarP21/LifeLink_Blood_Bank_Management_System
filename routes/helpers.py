"""Shared domain helpers for notifications, inventory updates, and UI badges."""

from database import db
from database.models import BloodInventory, InventoryHistory, Notification


def create_notification(user_id: int, title: str, message: str, category: str = "info") -> None:
    """Persist an in-app notification for a user."""
    notif = Notification(
        user_id=user_id,
        title=title[:150],
        message=message,
        category=category,
        is_read=False,
    )
    db.session.add(notif)


def adjust_inventory(
    blood_group: str,
    delta_units: int,
    change_type: str,
    reference_note: str,
    admin_id: int | None = None,
) -> tuple[bool, str]:
    """Safely adjust blood_inventory and write an audit row in inventory_history."""
    inventory = BloodInventory.query.filter_by(blood_group=blood_group).first()
    if inventory is None:
        inventory = BloodInventory(blood_group=blood_group, units_available=0)
        db.session.add(inventory)
        db.session.flush()

    new_units = inventory.units_available + delta_units
    if new_units < 0:
        return (
            False,
            f"Insufficient {blood_group} stock ({inventory.units_available} units available).",
        )

    inventory.units_available = new_units
    inventory.last_updated_by_admin_id = admin_id
    history = InventoryHistory(
        blood_group=blood_group,
        change_type=change_type,
        units_changed=delta_units,
        units_after=new_units,
        reference_note=reference_note[:255],
        admin_id=admin_id,
    )
    db.session.add(history)
    return True, f"{blood_group} inventory updated to {new_units} unit(s)."


STATUS_BADGE_MAP = {
    "Pending": "badge-warning",
    "Pending Verification": "badge-warning",
    "Pending Consent": "badge-warning",
    "Under Review": "badge-info",
    "Verified": "badge-info",
    "Matched": "badge-primary",
    "Donor Matched": "badge-primary",
    "Donation Scheduled": "badge-info",
    "Approved": "badge-success",
    "Completed": "badge-success",
    "Fulfilled": "badge-success",
    "Rejected": "badge-danger",
}


def status_badge_class(status: str) -> str:
    """Return CSS badge class for a workflow status."""
    return STATUS_BADGE_MAP.get(status, "badge-neutral")
