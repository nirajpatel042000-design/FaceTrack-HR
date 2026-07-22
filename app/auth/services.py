from datetime import datetime, timedelta, timezone

from flask import current_app

from app.models import Admin, Employee


def authenticate_user(username, password):
    """Authenticate a user with rate limiting.

    Locks account for 15 minutes after 5 failed attempts.
    """

    # Try admin first
    admin = Admin.query.filter(
        (Admin.username == username) |
        (Admin.email == username)
    ).first()

    if admin:
        # Check if account is locked
        if admin.locked_until and admin.locked_until > datetime.now(timezone.utc):
            remaining = (admin.locked_until - datetime.now(timezone.utc)).seconds // 60
            current_app.logger.warning(
                f"Login attempt on locked admin account: {admin.username}"
            )
            return None

        if admin.check_password(password):
            # Successful login — reset attempts
            admin.failed_login_attempts = 0
            admin.locked_until = None
            admin.last_login = datetime.now(timezone.utc)
            from app.extensions import db
            db.session.commit()
            current_app.logger.info(f"Admin login successful: {admin.username}")
            return admin
        else:
            # Failed attempt
            admin.failed_login_attempts = (admin.failed_login_attempts or 0) + 1
            if admin.failed_login_attempts >= 5:
                admin.locked_until = datetime.now(timezone.utc) + timedelta(minutes=15)
                current_app.logger.warning(
                    f"Admin account locked: {admin.username} "
                    f"(5 failed attempts, locked until {admin.locked_until})"
                )
            from app.extensions import db
            db.session.commit()
            return None

    # Try employee
    employee = Employee.query.filter(
        (Employee.employee_code == username) |
        (Employee.email == username)
    ).first()

    if employee:
        # Check if account is locked
        if employee.locked_until and employee.locked_until > datetime.now(timezone.utc):
            remaining = (employee.locked_until - datetime.now(timezone.utc)).seconds // 60
            current_app.logger.warning(
                f"Login attempt on locked employee account: {employee.employee_code}"
            )
            return None

        if employee.check_password(password):
            # Successful login — reset attempts
            employee.failed_login_attempts = 0
            employee.locked_until = None
            employee.last_login = datetime.now(timezone.utc)
            from app.extensions import db
            db.session.commit()
            current_app.logger.info(f"Employee login successful: {employee.employee_code}")
            return employee
        else:
            # Failed attempt
            employee.failed_login_attempts = (employee.failed_login_attempts or 0) + 1
            if employee.failed_login_attempts >= 5:
                employee.locked_until = datetime.now(timezone.utc) + timedelta(minutes=15)
                current_app.logger.warning(
                    f"Employee account locked: {employee.employee_code} "
                    f"(5 failed attempts, locked until {employee.locked_until})"
                )
            from app.extensions import db
            db.session.commit()
            return None

    current_app.logger.warning(f"Login attempt with unknown username: {username}")
    return None

