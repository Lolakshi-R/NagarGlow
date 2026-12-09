import os
import tempfile
from datetime import timedelta
from dotenv import load_dotenv

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))


class Config:
    """Base configuration for NagarGlow."""

    APP_NAME = os.getenv("APP_NAME", "NagarGlow")
    SECRET_KEY = os.getenv("SECRET_KEY", "nagarglow-fallback-secret-key")

    DB_PATH = os.path.join(BASE_DIR, "database", "nagarglow.db")
    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL", f"sqlite:///{DB_PATH}"
    )
    if SQLALCHEMY_DATABASE_URI.startswith("sqlite:///") and not os.path.isabs(
        SQLALCHEMY_DATABASE_URI.replace("sqlite:///", "")
    ):
        rel_path = SQLALCHEMY_DATABASE_URI.replace("sqlite:///", "")
        SQLALCHEMY_DATABASE_URI = f"sqlite:///{os.path.join(BASE_DIR, rel_path)}"

    SQLALCHEMY_TRACK_MODIFICATIONS = False

    UPLOAD_FOLDER = os.path.join(BASE_DIR, os.getenv("UPLOAD_FOLDER", "static/uploads"))
    COMPLAINT_UPLOAD_FOLDER = os.path.join(UPLOAD_FOLDER, "complaints")
    REPAIR_UPLOAD_FOLDER = os.path.join(UPLOAD_FOLDER, "repairs")
    ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp", "gif"}
    MAX_CONTENT_LENGTH = int(os.getenv("MAX_CONTENT_LENGTH", 16 * 1024 * 1024))

    PERMANENT_SESSION_LIFETIME = timedelta(days=7)
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"

    DEFAULT_CITY_LAT = float(os.getenv("DEFAULT_CITY_LAT", 28.6139))
    DEFAULT_CITY_LNG = float(os.getenv("DEFAULT_CITY_LNG", 77.2090))


class TestingConfig(Config):
    """Configuration used during automated pytest runs."""

    TESTING = True
    WTF_CSRF_ENABLED = False
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    UPLOAD_FOLDER = os.path.join(tempfile.gettempdir(), "nagarglow_test_uploads")
    COMPLAINT_UPLOAD_FOLDER = os.path.join(UPLOAD_FOLDER, "complaints")
    REPAIR_UPLOAD_FOLDER = os.path.join(UPLOAD_FOLDER, "repairs")
