"""Application configuration.

The database connection is resolved in this order:

1. ``DATABASE_URL`` — full SQLAlchemy URL (recommended for production).
2. ``DB_*`` variables — a MySQL 8 URL is assembled from them.
3. Local SQLite file — zero-configuration fallback for development and demos.

Set ``FLASK_ENV`` (or ``APP_ENV``) to ``development``, ``testing`` or
``production`` to select a configuration class.
"""

import os
from pathlib import Path
from urllib.parse import quote_plus

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
INSTANCE_DIR = BASE_DIR / "instance"

load_dotenv(BASE_DIR / ".env")


def _sqlite_uri() -> str:
    INSTANCE_DIR.mkdir(parents=True, exist_ok=True)
    return f"sqlite:///{(INSTANCE_DIR / 'facetrack.db').as_posix()}"


def _database_uri() -> str:
    """Build a database URI from the environment with a safe local fallback."""
    explicit_url = os.getenv("DATABASE_URL")
    if explicit_url:
        return explicit_url

    db_name = os.getenv("DB_NAME")
    db_username = os.getenv("DB_USERNAME")
    if db_name and db_username:
        username = quote_plus(db_username)
        password = quote_plus(os.getenv("DB_PASSWORD", ""))
        host = os.getenv("DB_HOST", "127.0.0.1")
        port = os.getenv("DB_PORT", "3306")
        return (
            f"mysql+pymysql://{username}:{password}@{host}:{port}/{db_name}"
            "?charset=utf8mb4"
        )

    return _sqlite_uri()


def _engine_options(uri: str) -> dict:
    """Return sensible SQLAlchemy engine options for the selected database."""
    if uri.startswith("mysql"):
        return {
            "pool_pre_ping": True,
            "pool_recycle": 280,
            "pool_size": int(os.getenv("DB_POOL_SIZE", "10")),
            "max_overflow": int(os.getenv("DB_MAX_OVERFLOW", "20")),
        }
    return {}


class BaseConfig:
    """Configuration shared by every environment."""

    SECRET_KEY = os.getenv("SECRET_KEY", "dev-only-change-me")

    SQLALCHEMY_DATABASE_URI = _database_uri()
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = _engine_options(SQLALCHEMY_DATABASE_URI)

    UPLOAD_FOLDER = os.getenv(
        "UPLOAD_FOLDER",
        str(INSTANCE_DIR / "uploads"),
    )
    MAX_CONTENT_LENGTH = int(os.getenv("MAX_CONTENT_LENGTH", 10 * 1024 * 1024))

    # Session / cookie hardening. Secure cookies are enabled in production.
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    REMEMBER_COOKIE_HTTPONLY = True
    REMEMBER_COOKIE_SAMESITE = "Lax"

    WTF_CSRF_TIME_LIMIT = int(os.getenv("CSRF_TIME_LIMIT", 3600))

    # Face recognition sample count (also available in app.config package).
    FACE_SAMPLE_COUNT = int(os.getenv("FACE_SAMPLE_COUNT", 100))
    FACE_MATCH_THRESHOLD = float(os.getenv("FACE_MATCH_THRESHOLD", 0.5))


class DevelopmentConfig(BaseConfig):
    """Local development configuration."""

    DEBUG = True
    SESSION_COOKIE_SECURE = False
    REMEMBER_COOKIE_SECURE = False


class TestingConfig(BaseConfig):
    """Isolated configuration used by the test suite."""

    TESTING = True
    DEBUG = False

    SQLALCHEMY_DATABASE_URI = os.getenv("TEST_DATABASE_URL", "sqlite:///:memory:")
    SQLALCHEMY_ENGINE_OPTIONS = {}

    WTF_CSRF_ENABLED = False
    SESSION_COOKIE_SECURE = False
    REMEMBER_COOKIE_SECURE = False


class ProductionConfig(BaseConfig):
    """Production configuration.

    ``SECRET_KEY`` and a MySQL ``DATABASE_URL`` (or all ``DB_*`` variables)
    must be supplied through the environment.
    """

    DEBUG = False
    SECRET_KEY = os.getenv("SECRET_KEY")

    SESSION_COOKIE_SECURE = True
    REMEMBER_COOKIE_SECURE = True

    PREFERRED_URL_SCHEME = "https"


config_map = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}

ActiveConfig = config_map.get(
    os.getenv("FLASK_ENV", os.getenv("APP_ENV", "development")).lower(),
    DevelopmentConfig,
)


def validate_config(config) -> None:
    """Fail fast when production is started without required secrets."""
    if config is ProductionConfig:
        if not config.SECRET_KEY:
            raise RuntimeError("SECRET_KEY must be set in production.")
        if not config.SQLALCHEMY_DATABASE_URI.startswith("mysql"):
            raise RuntimeError(
                "Production requires a MySQL DATABASE_URL or DB_* variables."
            )
