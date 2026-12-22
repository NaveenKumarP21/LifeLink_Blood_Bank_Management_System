
"""Database initialization and secure initial admin setup script."""

import argparse
from getpass import getpass
import os
from pathlib import Path
import sys

import pymysql
from dotenv import load_dotenv

# Ensure project root is importable when running as:
# python database/init_db.py
PROJECT_ROOT = Path(__file__).resolve().parent.parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

load_dotenv(PROJECT_ROOT / ".env")

from config import BLOOD_GROUPS, Config
from database import db
from database.models import Admin, BloodInventory


def create_mariadb_database_if_needed() -> None:
    """Create the database only when using a MySQL/MariaDB backend."""

    uri = Config.SQLALCHEMY_DATABASE_URI

    # PostgreSQL and SQLite databases are managed separately.
    if not (uri.startswith("mysql+") or uri.startswith("mysql://")):
        return

    conn = pymysql.connect(
        host=Config.DB_HOST,
        port=Config.DB_PORT,
        user=Config.DB_USER,
        password=Config.DB_PASSWORD,
        charset="utf8mb4",
        autocommit=True,
    )

    try:
        with conn.cursor() as cursor:
            safe_db_name = Config.DB_NAME.replace("`", "")

            cursor.execute(
                f"CREATE DATABASE IF NOT EXISTS `{safe_db_name}` "
                "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
            )
    finally:
        conn.close()


def seed_blood_inventory() -> None:
    """Ensure all 8 standard blood groups exist in blood_inventory."""

    existing = {
        row.blood_group
        for row in BloodInventory.query.all()
    }

    added = 0

    for bg in BLOOD_GROUPS:
        if bg not in existing:
            db.session.add(
                BloodInventory(
                    blood_group=bg,
                    units_available=0
                )
            )
            added += 1

    if added:
        db.session.commit()


def ensure_initial_admin(
    interactive: bool = False
) -> tuple[bool, str]:
    """Create the initial admin account from environment variables or prompt."""

    admin_email = os.environ.get(
        "ADMIN_EMAIL", ""
    ).strip().lower()

    admin_name = os.environ.get(
        "ADMIN_NAME",
        "LifeLink Administrator"
    ).strip()

    admin_password = os.environ.get(
        "ADMIN_PASSWORD", ""
    )

    if Admin.query.first() is not None:
        return (
            False,
            "An admin account already exists; skipping admin creation."
        )

    if not admin_email or not admin_password:

        if not interactive:
            return (
                False,
                "ADMIN_EMAIL or ADMIN_PASSWORD not set. "
                "Set them in the environment or run "
                "`python database/init_db.py --create-admin`."
            )

        print("\n--- Secure Initial Admin Setup ---")

        admin_name = (
            input(
                "Admin Full Name [LifeLink Administrator]: "
            ).strip()
            or "LifeLink Administrator"
        )

        admin_email = input(
            "Admin Email: "
        ).strip().lower()

        while not admin_email or "@" not in admin_email:
            admin_email = input(
                "Please enter a valid Admin Email: "
            ).strip().lower()

        while True:
            pw1 = getpass(
                "Admin Password (min 8 chars): "
            )

            pw2 = getpass(
                "Confirm Admin Password: "
            )

            if len(pw1) < 8:
                print(
                    "Password must be at least 8 characters."
                )

            elif pw1 != pw2:
                print(
                    "Passwords do not match."
                )

            else:
                admin_password = pw1
                break

    if len(admin_password) < 8:
        raise ValueError(
            "Initial ADMIN_PASSWORD must be at least 8 characters long."
        )

    admin = Admin(
        full_name=admin_name,
        email=admin_email,
        is_active=True
    )

    admin.set_password(admin_password)

    db.session.add(admin)
    db.session.commit()

    return (
        True,
        f"Initial admin account created for {admin_email}."
    )


def initialize_database(
    app,
    interactive_admin: bool = False
) -> None:
    """Create database tables, blood inventory rows, and initial admin."""

    create_mariadb_database_if_needed()

    with app.app_context():

        db.create_all()

        seed_blood_inventory()

        created, msg = ensure_initial_admin(
            interactive=interactive_admin
        )

        print(
            f"[DB INIT] Tables ready. "
            f"Blood groups seeded. {msg}"
        )


if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description="Initialize LifeLink database."
    )

    parser.add_argument(
        "--create-admin",
        action="store_true",
        help=(
            "Interactively prompt for initial admin credentials "
            "if environment variables are missing."
        ),
    )

    args = parser.parse_args()

    from app import create_app

    flask_app = create_app()

    initialize_database(
        flask_app,
        interactive_admin=args.create_admin
    )
