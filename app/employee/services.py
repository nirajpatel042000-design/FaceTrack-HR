from flask import current_app
from sqlalchemy.exc import IntegrityError

from app.config import DEFAULT_EMPLOYEE_PASSWORD
from app.extensions import db
from app.models import Employee
from app.employee.utils import generate_employee_code


class EmployeeService:
    @staticmethod
    def validate_password(password):
        from app.employee.utils import validate_password_strength

        return validate_password_strength(password)

    @staticmethod
    def _email_in_use(email, exclude_id=None):
        query = Employee.query.filter(Employee.email == email)
        if exclude_id is not None:
            query = query.filter(Employee.id != exclude_id)
        return query.first() is not None

    @staticmethod
    def create_employee(form):
        """Create a new employee and return ``(employee, error)``."""
        if EmployeeService._email_in_use(form.email.data):
            return None, "An employee with this email already exists."

        try:
            employee = Employee(
                employee_code=generate_employee_code(),
                first_name=form.first_name.data.strip(),
                last_name=form.last_name.data.strip(),
                email=form.email.data.strip().lower(),
                phone=form.phone.data,
                gender=form.gender.data,
                designation=form.designation.data,
                joining_date=form.joining_date.data,
                department_id=form.department_id.data or None,
            )
            employee.set_password(DEFAULT_EMPLOYEE_PASSWORD)

            db.session.add(employee)
            db.session.commit()

            current_app.logger.info(
                "Employee created: %s (%s)", employee.employee_code, employee.email
            )
            return employee, None

        except IntegrityError:
            db.session.rollback()
            return None, "An employee with this email or code already exists."
        except Exception as exc:  # pragma: no cover - defensive logging
            db.session.rollback()
            current_app.logger.exception("Failed to create employee")
            return None, str(exc)

    @staticmethod
    def update_employee(employee, form):
        """Update an existing employee and return ``(success, error)``."""
        if EmployeeService._email_in_use(form.email.data, exclude_id=employee.id):
            return False, "An employee with this email already exists."

        try:
            employee.first_name = form.first_name.data.strip()
            employee.last_name = form.last_name.data.strip()
            employee.email = form.email.data.strip().lower()
            employee.phone = form.phone.data
            employee.gender = form.gender.data
            employee.designation = form.designation.data
            employee.joining_date = form.joining_date.data
            employee.department_id = form.department_id.data or None

            db.session.commit()
            current_app.logger.info(
                "Employee updated: %s (%s)", employee.employee_code, employee.email
            )
            return True, None

        except IntegrityError:
            db.session.rollback()
            return False, "An employee with this email already exists."
        except Exception as exc:  # pragma: no cover - defensive logging
            db.session.rollback()
            current_app.logger.exception(
                "Failed to update employee %s", employee.id
            )
            return False, str(exc)

    @staticmethod
    def delete_employee(employee):
        """Soft-delete an employee by deactivating the account."""
        try:
            employee.is_active = False
            db.session.commit()
            current_app.logger.info(
                "Employee deactivated: %s (%s)",
                employee.employee_code,
                employee.email,
            )
            return True, None
        except Exception as exc:  # pragma: no cover - defensive logging
            db.session.rollback()
            current_app.logger.exception(
                "Failed to deactivate employee %s", employee.id
            )
            return False, str(exc)

    @staticmethod
    def activate_employee(employee):
        """Reactivate a previously deactivated employee."""
        try:
            employee.is_active = True
            employee.failed_login_attempts = 0
            employee.locked_until = None
            db.session.commit()
            current_app.logger.info(
                "Employee reactivated: %s", employee.employee_code
            )
            return True, None
        except Exception as exc:  # pragma: no cover - defensive logging
            db.session.rollback()
            current_app.logger.exception(
                "Failed to reactivate employee %s", employee.id
            )
            return False, str(exc)
