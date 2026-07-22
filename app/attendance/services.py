from datetime import date, datetime, time

from flask import current_app
from sqlalchemy.orm import joinedload

from app.extensions import db
from app.models import Attendance, Employee
from app.models.constants import AttendanceStatus


class AttendanceService:
    """Centralised attendance business logic shared by manual and face routes."""

    @staticmethod
    def get_today_record(employee_id):
        """Return today's attendance record for an employee, or None."""
        return Attendance.query.filter_by(
            employee_id=employee_id,
            attendance_date=date.today()
        ).first()

    @staticmethod
    def _validate_employee_state(employee_id):
        """Validate that the employee is active and has face data registered.

        Returns (employee, None) on success, or (None, error_dict) on failure.
        """
        employee = db.session.get(Employee, employee_id)
        if not employee:
            return None, {
                "success": False,
                "record": None,
                "message": "Employee not found.",
                "category": "danger"
            }
        if not employee.is_active:
            return None, {
                "success": False,
                "record": None,
                "message": "Account is deactivated. Contact admin.",
                "category": "danger"
            }
        if not employee.face_data_path:
            return None, {
                "success": False,
                "record": None,
                "message": "Face not registered. Please capture face data first.",
                "category": "warning"
            }
        return employee, None

    @staticmethod
    def check_in(employee_id, method="Manual"):
        """Perform a check-in for the given employee.

        Validates employee state (active + face data) before allowing check-in.

        Returns a dict with:
            success (bool)
            record (Attendance or None)
            message (str)
            category (str) — flash category
        """
        try:
            # Validate employee state first
            _, error = AttendanceService._validate_employee_state(employee_id)
            if error:
                return error

            today = date.today()

            existing = Attendance.query.filter_by(
                employee_id=employee_id,
                attendance_date=today
            ).first()

            if existing:
                return {
                    "success": False,
                    "record": existing,
                    "message": "Already checked in today.",
                    "category": "warning"
                }

            attendance.check_out = datetime.now()
            status = AttendanceStatus.LATE if now.time() > time(9, 15) else AttendanceStatus.PRESENT

            attendance = Attendance(
                employee_id=employee_id,
                attendance_date=today,
                check_in=now,
                status=status,
                attendance_method=method
            )

            db.session.add(attendance)
            db.session.commit()

            return {
                "success": True,
                "record": attendance,
                "message": "Check-In successful.",
                "category": "success"
            }

        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f"Check-in error for emp {employee_id}: {e}")
            return {
                "success": False,
                "record": None,
                "message": f"Check-In failed: {e}",
                "category": "danger"
            }

    @staticmethod
    def check_out(employee_id):
        """Perform a check-out for the given employee.

        Validates employee state (active + face data) before allowing check-out.

        Returns a dict with:
            success (bool)
            record (Attendance or None)
            message (str)
            category (str) — flash category
        """
        try:
            # Validate employee state first
            _, error = AttendanceService._validate_employee_state(employee_id)
            if error:
                return error

            today = date.today()

            attendance = Attendance.query.filter_by(
                employee_id=employee_id,
                attendance_date=today
            ).first()

            if attendance is None:
                return {
                    "success": False,
                    "record": None,
                    "message": "Check-In first before checking out.",
                    "category": "danger"
                }

            if attendance.check_out:
                return {
                    "success": False,
                    "record": attendance,
                    "message": "Already checked out today.",
                    "category": "warning"
                }

            if attendance.check_in is None:
                return {
                    "success": False,
                    "record": attendance,
                    "message": "Invalid attendance record (no check-in time).",
                    "category": "danger"
                }

            attendance.check_out = datetime.now(timezone.utc)
            duration = (
                attendance.check_out - attendance.check_in
            ).total_seconds() / 3600
            attendance.working_hours = round(duration, 2)

            db.session.commit()

            return {
                "success": True,
                "record": attendance,
                "message": "Check-Out successful.",
                "category": "success"
            }

        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f"Check-out error for emp {employee_id}: {e}")
            return {
                "success": False,
                "record": None,
                "message": f"Check-Out failed: {e}",
                "category": "danger"
            }

    @staticmethod
    def get_attendance_with_relations(query):
        """Apply joinedload to avoid N+1 queries on attendance lists."""
        return query.options(
            joinedload(Attendance.employee).joinedload(Employee.department)
        )

    @staticmethod
    def validate_date(date_str, field_name="Date"):
        """Validate a date string. Returns (date_obj, error_message)."""
        if not date_str:
            return None, None
        try:
            return datetime.strptime(date_str, "%Y-%m-%d").date(), None
        except (ValueError, TypeError):
            return None, f"Invalid {field_name} format. Use YYYY-MM-DD."

