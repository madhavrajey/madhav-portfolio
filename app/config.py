import os
from datetime import timedelta

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _truthy(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


class Config:
    # --- Core ---------------------------------------------------------
    SECRET_KEY = os.environ.get("SECRET_KEY")
    if not SECRET_KEY:
        raise RuntimeError(
            "SECRET_KEY is not set. Create a .env file from .env.example "
            "and set a strong random SECRET_KEY before starting the app."
        )

    # --- Database -------------------------------------------------------
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL", f"sqlite:///{os.path.join(BASE_DIR, 'portfolio.db')}"
    )
    # Some hosts (e.g. Heroku/Render) still hand out postgres:// URLs.
    if SQLALCHEMY_DATABASE_URI.startswith("postgres://"):
        SQLALCHEMY_DATABASE_URI = SQLALCHEMY_DATABASE_URI.replace(
            "postgres://", "postgresql://", 1
        )
    # Force the psycopg2 driver (the one in requirements.txt) regardless of
    # which driver the host's connection string names. Neon's Vercel
    # integration, for one, emits postgresql+psycopg:// (psycopg3), which
    # would otherwise crash with "No module named 'psycopg'" since only
    # psycopg2-binary is installed.
    if SQLALCHEMY_DATABASE_URI.startswith("postgresql+psycopg://"):
        SQLALCHEMY_DATABASE_URI = SQLALCHEMY_DATABASE_URI.replace(
            "postgresql+psycopg://", "postgresql+psycopg2://", 1
        )
    elif SQLALCHEMY_DATABASE_URI.startswith("postgresql://"):
        SQLALCHEMY_DATABASE_URI = SQLALCHEMY_DATABASE_URI.replace(
            "postgresql://", "postgresql+psycopg2://", 1
        )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    # Serverless hosts reuse warm processes across requests, but managed
    # Postgres (e.g. Neon) silently closes idle connections after a short
    # timeout. Without pre_ping, the next request to grab that pooled
    # connection crashes with "SSL connection has been closed unexpectedly"
    # instead of transparently reconnecting.
    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_pre_ping": True,
        "pool_recycle": 280,
    }

    # --- Admin panel private path ---------------------------------------
    # This is the single source of truth for the private admin URL prefix.
    # It is never hardcoded anywhere else in the codebase.
    ADMIN_URL_PREFIX = os.environ.get("ADMIN_URL_PREFIX", "secure-admin-7x9").strip("/")

    # --- Sessions / cookies ----------------------------------------------
    PERMANENT_SESSION_LIFETIME = timedelta(
        minutes=int(os.environ.get("SESSION_LIFETIME_MINUTES", "45"))
    )
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = _truthy(os.environ.get("SESSION_COOKIE_SECURE"), default=False)

    # --- CSRF (Flask-WTF) --------------------------------------------------
    WTF_CSRF_TIME_LIMIT = None  # tied to session lifetime instead of a fixed value

    # --- Rate limiting -------------------------------------------------------
    RATELIMIT_STORAGE_URI = os.environ.get("RATELIMIT_STORAGE_URI", "memory://")

    # --- Uploads ---------------------------------------------------------------
    UPLOAD_FOLDER = os.path.join(BASE_DIR, os.environ.get("UPLOAD_FOLDER", "app/static/uploads"))
    MAX_CONTENT_LENGTH = int(os.environ.get("MAX_UPLOAD_SIZE_MB", "5")) * 1024 * 1024
    ALLOWED_IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "webp", "gif"}

    # --- Mail (optional) ---------------------------------------------------------
    SMTP_HOST = os.environ.get("SMTP_HOST")
    SMTP_PORT = int(os.environ.get("SMTP_PORT", "587"))
    SMTP_USERNAME = os.environ.get("SMTP_USERNAME")
    SMTP_PASSWORD = os.environ.get("SMTP_PASSWORD")
    CONTACT_NOTIFY_EMAIL = os.environ.get("CONTACT_NOTIFY_EMAIL")
