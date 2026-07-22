import os
from dotenv import load_dotenv

load_dotenv()


class BaseConfig:
    """Base configuration shared across all environments."""

    SECRET_KEY = os.getenv(
        "SECRET_KEY",
        os.urandom(32).hex()
    )

    SQLALCHEMY_DATABASE_URI = (
        f"mysql+pymysql://{os.getenv('DB_USERNAME')}:{os.getenv('DB_PASSWORD')}"
        f"@{os.getenv('DB_HOST')}:{os.getenv('DB_PORT')}/{os.getenv('DB_NAME')}"
    )

    SQLALCHEMY_TRACK_MODIFICATIONS = False

    UPLOAD_FOLDER = os.getenv(
        "UPLOAD_FOLDER",
        os.path.join(os.path.dirname(__file__), "instance", "uploads")
    )

    MAX_CONTENT_LENGTH = 10 * 1024 * 1024  # 10 MB


class DevelopmentConfig(BaseConfig):
    """Development environment configuration."""

    DEBUG = True

    SECRET_KEY = os.getenv(
        "SECRET_KEY",
        os.urandom(32).hex()
    )


class TestingConfig(BaseConfig):
    """Testing environment configuration."""

    TESTING = True

    DEBUG = False

    SQLALCHEMY_DATABASE_URI = os.getenv(
        "TEST_DATABASE_URL",
        "sqlite:///:memory:"
    )

    WTF_CSRF_ENABLED = False


class ProductionConfig(BaseConfig):
    """Production environment configuration."""

    DEBUG = False

    SECRET_KEY = os.getenv(
        "SECRET_KEY"
    )

    SESSION_COOKIE_SECURE = True

    SESSION_COOKIE_HTTPONLY = True

    SESSION_COOKIE_SAMESITE = "Lax"


# Export the active config class based on FLASK_ENV
config_map = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}

ActiveConfig = config_map.get(
    os.getenv("FLASK_ENV", "development"),
    DevelopmentConfig
)

