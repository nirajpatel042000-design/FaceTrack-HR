from flask import current_app

from app.extensions import db
from app.models import Employee
from app.employee.utils import (
    generate_employee_code,
    validate_password_strength
)


class EmployeeService:

    @staticmethod
    def validate_password(password):
        """Validate password against security policy."""
        return validate_password_strength(password)

    @staticmethod
    def create_employee(form):
        """Create a new employee with transaction handling."""

        try:
            employee = Employee(
                employee_code=generate_employee_code(),
                first_name=form.first_name.data,
                last_name=form.last_name.data,
                email=form.email.data,
                phone=form.phone.data,
                gender=form.gender.data,
                designation=form.designation.data,
                joining_date=form.joining_date.data,
                department_id=form.department_id.data or None
            )

            # Enforce strong default password
            employee.set_password("Employee@123")

            db.session.add(employee)
            db.session.commit()

            current_app.logger.info(
                f"Employee created: {employee.employee_code} ({employee.email})"
            )

            return employee, None

        except Exception as e:
            db.session.rollback()
            current_app.logger.error(
                f"Failed to create employee: {str(e)}"
            )
            return None, str(e)

    @staticmethod
    def update_employee(employee, form):
        """Update an existing employee with transaction handling."""

        try:
            employee.first_name = form.first_name.data
            employee.last_name = form.last_name.data
            employee.email = form.email.data
            employee.phone = form.phone.data
            employee.gender = form.gender.data
            employee.designation = form.designation.data
            employee.joining_date = form.joining_date.data
            employee.department_id = form.department_id.data or None

            db.session.commit()

            current_app.logger.info(
                f"Employee updated: {employee.employee_code} ({employee.email})"
            )

            return True, None

        except Exception as e:
            db.session.rollback()
            current_app.logger.error(
                f"Failed to update employee {employee.id}: {str(e)}"
            )
            return False, str(e)

    @staticmethod
    def delete_employee(employee):
        """Soft-delete an employee by deactivating instead of hard delete."""

        try:
            employee.is_active = False
            db.session.commit()

            current_app.logger.info(
                f"Employee deactivated: {employee.employee_code} ({employee.email})"
            )

            return True, None

        except Exception as e:
            db.session.rollback()
            current_app.logger.error(
                f"Failed to deactivate employee {employee.id}: {str(e)}"
            )
            return False, str(e)

