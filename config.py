
"""Application configuration for LifeLink Blood Bank Management System."""

from datetime import timedelta
import os
from urllib.parse import quote_plus

from dotenv import load_dotenv

load_dotenv()

BLOOD_GROUPS = ("A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-")

DONATION_STATUSES = (
    "Pending Verification",
    "Verified",
    "Matched",
    "Donation Scheduled",
    "Completed",
    "Rejected",
)

REQUEST_STATUSES = (
    "Pending",
    "Under Review",
    "Donor Matched",
    "Approved",
    "Rejected",
    "Fulfilled",
)

MATCH_STATUSES = (
    "Pending Consent",
    "Approved",
    "Rejected",
    "Completed",
)


def _build_database_uri() -> str:
    """Build SQLAlchemy database URI from DATABASE_URL or DB_* environment variables."""

    explicit_url = os.environ.get("DATABASE_URL", "").strip()

    if explicit_url:
        if explicit_url.startswith("mysql://"):
            return explicit_url.replace(
                "mysql://", "mysql+pymysql://", 1
            )

        if explicit_url.startswith("postgres://"):
            return explicit_url.replace(
                "postgres://", "postgresql+psycopg://", 1
            )

        if explicit_url.startswith("postgresql://"):
            return explicit_url.replace(
                "postgresql://", "postgresql+psycopg://", 1
            )

        return explicit_url

    db_user = quote_plus(os.environ.get("DB_USER", "root"))
    db_password = quote_plus(os.environ.get("DB_PASSWORD", ""))
    db_host = os.environ.get("DB_HOST", "localhost")
    db_port = os.environ.get("DB_PORT", "3306")
    db_name = os.environ.get("DB_NAME", "lifelink_db")

    return (
        f"mysql+pymysql://{db_user}:{db_password}"
        f"@{db_host}:{db_port}/{db_name}?charset=utf8mb4"
    )


class Config:
    """Base configuration shared across environments."""

    FLASK_ENV = os.environ.get("FLASK_ENV", "development")

    SECRET_KEY = os.environ.get("SECRET_KEY") or (
        "" if FLASK_ENV == "production"
        else "lifelink-dev-secret-key-change-in-env"
    )

    SQLALCHEMY_DATABASE_URI = _build_database_uri()

    SQLALCHEMY_TRACK_MODIFICATIONS = False

    SQLALCHEMY_ENGINE_OPTIONS = (
        {}
        if SQLALCHEMY_DATABASE_URI.startswith("sqlite")
        else {"pool_pre_ping": True, "pool_recycle": 280}
    )

    WTF_CSRF_ENABLED = (
        os.environ.get("WTF_CSRF_ENABLED", "true").lower() == "true"
    )

    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = FLASK_ENV == "production"

    PERMANENT_SESSION_LIFETIME = timedelta(hours=4)

    DB_HOST = os.environ.get("DB_HOST", "localhost")
    DB_PORT = int(os.environ.get("DB_PORT", "3306"))
    DB_USER = os.environ.get("DB_USER", "root")
    DB_PASSWORD = os.environ.get("DB_PASSWORD", "")
    DB_NAME = os.environ.get("DB_NAME", "lifelink_db")


class TestingConfig(Config):
    """Isolated testing configuration."""

    TESTING = True
    WTF_CSRF_ENABLED = True
    SECRET_KEY = "lifelink-test-secret-key"

    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "TEST_DATABASE_URL",
        "sqlite:///:memory:"
    )

    SQLALCHEMY_ENGINE_OPTIONS = {}
    SESSION_COOKIE_SECURE = False
