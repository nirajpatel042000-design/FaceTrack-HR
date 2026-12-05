"""Authentication and login rate limiting."""

from datetime import timedelta

from flask import current_app

from app.extensions import db
from app.models import Admin, Employee
from app.utils import as_naive_utc, utcnow

MAX_FAILED_ATTEMPTS = 5
LOCKOUT_MINUTES = 15


def _is_locked(user) -> bool:
    locked_until = as_naive_utc(user.locked_until)
    return bool(locked_until and locked_until > utcnow())


def _register_failure(user):
    user.failed_login_attempts = (user.failed_login_attempts or 0) + 1
    if user.failed_login_attempts >= MAX_FAILED_ATTEMPTS:
        user.locked_until = utcnow() + timedelta(minutes=LOCKOUT_MINUTES)
        current_app.logger.warning(
            "Account locked after %s failed attempts: %s",
            user.failed_login_attempts,
            getattr(user, "username", getattr(user, "employee_code", user.id)),
        )
    db.session.commit()


def _register_success(user):
    user.failed_login_attempts = 0
    user.locked_until = None
    user.last_login = utcnow()
    db.session.commit()


def authenticate_user(username, password):
    """Authenticate an admin or employee with lockout after repeated failures.

    Returns the user instance on success and ``None`` on failure.
    """
    username = (username or "").strip()
    if not username or not password:
        return None

    admin = Admin.query.filter(
        (Admin.username == username) | (Admin.email == username)
    ).first()

    if admin is not None:
        if _is_locked(admin):
            current_app.logger.warning(
                "Login attempt on locked admin account: %s", admin.username
            )
            return None

        if admin.check_password(password):
            _register_success(admin)
            current_app.logger.info("Admin login successful: %s", admin.username)
            return admin

        _register_failure(admin)
        return None

    employee = Employee.query.filter(
        (Employee.employee_code == username) | (Employee.email == username)
    ).first()

    if employee is not None:
        if _is_locked(employee):
            current_app.logger.warning(
                "Login attempt on locked employee account: %s",
                employee.employee_code,
            )
            return None

        if not employee.is_active:
            current_app.logger.warning(
                "Login attempt on deactivated employee: %s", employee.employee_code
            )
            return None

        if employee.check_password(password):
            _register_success(employee)
            current_app.logger.info(
                "Employee login successful: %s", employee.employee_code
            )
            return employee

        _register_failure(employee)
        return None

    current_app.logger.warning("Login attempt with unknown username: %s", username)
    return None
