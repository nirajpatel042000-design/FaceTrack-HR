from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_migrate import Migrate
from flask_wtf.csrf import CSRFProtect
from flask import flash

db = SQLAlchemy()
migrate = Migrate()
login_manager = LoginManager()
csrf = CSRFProtect()


def safe_commit(success_message=None, error_message="Database error occurred."):
    """Attempt to commit the current DB session with error handling.

    Optionally flash a success or error message. Returns True on success.
    """
    try:
        db.session.commit()
        if success_message:
            flash(success_message, "success")
        return True
    except Exception as e:
        db.session.rollback()
        flash(f"{error_message}: {e}", "danger")
        return False
