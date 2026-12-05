"""Attendance business logic shared by manual and face-recognition flows."""

from datetime import date, datetime

from flask import current_app
from sqlalchemy.orm import joinedload

from app.config import LATE_AFTER
from app.extensions import db
from app.models import Attendance, Employee, Leave
from app.models.constants import AttendanceStatus, LeaveStatus
from app.utils import utcnow


class AttendanceService:
    """Centralised attendance operations for routes and CLI commands."""

    @staticmethod
    def get_today_record(employee_id):
        return Attendance.query.filter_by(
            employee_id=employee_id,
            attendance_date=date.today(),
        ).first()

    @staticmethod
    def _validate_employee_state(employee_id, require_face=False):
        """Return ``(employee, error)`` for an attendance operation."""
        employee = db.session.get(Employee, employee_id)
        if employee is None:
            return None, {
                "success": False,
                "record": None,
                "message": "Employee not found.",
                "category": "danger",
            }
        if not employee.is_active:
            return None, {
                "success": False,
                "record": None,
                "message": "Account is deactivated. Contact an administrator.",
                "category": "danger",
            }
        if require_face and not employee.face_data_path:
            return None, {
                "success": False,
                "record": None,
                "message": "Face not registered. Capture face data first.",
                "category": "warning",
            }
        return employee, None

    @staticmethod
    def check_in(employee_id, method="Manual", require_face=False):
        """Check an employee in for today.

        Manual check-in (admin dashboard) does not require a face profile.
        Face-recognition check-in passes ``require_face=True``.
        """
        try:
            _, error = AttendanceService._validate_employee_state(
                employee_id, require_face=require_face
            )
            if error:
                return error

            today = date.today()
            existing = Attendance.query.filter_by(
                employee_id=employee_id,
                attendance_date=today,
            ).first()

            if existing is not None:
                if existing.check_in is not None:
                    return {
                        "success": False,
                        "record": existing,
                        "message": "Already checked in today.",
                        "category": "warning",
                    }

                # An absent placeholder was created by the nightly job.
                existing.check_in = utcnow()
                existing.status = (
                    AttendanceStatus.LATE
                    if existing.check_in.time() > LATE_AFTER
                    else AttendanceStatus.PRESENT
                )
                existing.attendance_method = method
                db.session.commit()
                return {
                    "success": True,
                    "record": existing,
                    "message": "Check-in successful.",
                    "category": "success",
                }

            now = utcnow()
            status = (
                AttendanceStatus.LATE
                if now.time() > LATE_AFTER
                else AttendanceStatus.PRESENT
            )

            attendance = Attendance(
                employee_id=employee_id,
                attendance_date=today,
                check_in=now,
                status=status,
                attendance_method=method,
            )
            db.session.add(attendance)
            db.session.commit()

            return {
                "success": True,
                "record": attendance,
                "message": "Check-in successful.",
                "category": "success",
            }

        except Exception as exc:  # pragma: no cover - defensive logging
            db.session.rollback()
            current_app.logger.exception(
                "Check-in error for employee %s", employee_id
            )
            return {
                "success": False,
                "record": None,
                "message": f"Check-in failed: {exc}",
                "category": "danger",
            }

    @staticmethod
    def check_out(employee_id, require_face=False):
        """Check an employee out and calculate working hours."""
        try:
            _, error = AttendanceService._validate_employee_state(
                employee_id, require_face=require_face
            )
            if error:
                return error

            attendance = AttendanceService.get_today_record(employee_id)

            if attendance is None or attendance.check_in is None:
                return {
                    "success": False,
                    "record": attendance,
                    "message": "Check in first before checking out.",
                    "category": "danger",
                }

            if attendance.check_out is not None:
                return {
                    "success": False,
                    "record": attendance,
                    "message": "Already checked out today.",
                    "category": "warning",
                }

            now = utcnow()
            attendance.check_out = now
            attendance.working_hours = round(
                (now - attendance.check_in).total_seconds() / 3600, 2
            )
            db.session.commit()

            return {
                "success": True,
                "record": attendance,
                "message": (
                    f"Check-out successful ({attendance.working_hours:.2f} hrs)."
                ),
                "category": "success",
            }

        except Exception as exc:  # pragma: no cover - defensive logging
            db.session.rollback()
            current_app.logger.exception(
                "Check-out error for employee %s", employee_id
            )
            return {
                "success": False,
                "record": None,
                "message": f"Check-out failed: {exc}",
                "category": "danger",
            }

    @staticmethod
    def mark_absent_employees(on_date=None):
        """Create absent records for active employees without attendance.

        Employees with an approved leave request covering the date are marked
        ``On Leave`` instead of ``Absent``.
        """
        target_date = on_date or date.today()
        active_employees = Employee.query.filter_by(is_active=True).all()
        existing_ids = {
            row.employee_id
            for row in Attendance.query.filter_by(
                attendance_date=target_date
            ).all()
        }

        approved_leave_ids = {
            row.employee_id
            for row in Leave.query.filter(
                Leave.status == LeaveStatus.APPROVED,
                Leave.start_date <= target_date,
                Leave.end_date >= target_date,
            ).all()
        }

        created = 0
        for employee in active_employees:
            if employee.id in existing_ids:
                continue
            status = (
                AttendanceStatus.LEAVE
                if employee.id in approved_leave_ids
                else AttendanceStatus.ABSENT
            )
            db.session.add(
                Attendance(
                    employee_id=employee.id,
                    attendance_date=target_date,
                    status=status,
                    attendance_method="Manual",
                )
            )
            created += 1

        if created:
            db.session.commit()
        return created

    @staticmethod
    def get_attendance_with_relations(query):
        return query.options(
            joinedload(Attendance.employee).joinedload(Employee.department)
        )

    @staticmethod
    def validate_date(date_str, field_name="Date"):
        if not date_str:
            return None, None
        try:
            return datetime.strptime(date_str, "%Y-%m-%d").date(), None
        except (ValueError, TypeError):
            return None, f"Invalid {field_name} format. Use YYYY-MM-DD."
