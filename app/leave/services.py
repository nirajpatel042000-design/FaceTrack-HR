from app.models import Leave
from app.models.constants import LeaveStatus
from app.utils import utcnow


class LeaveBalanceService:
    """Dynamic leave balances derived from approved and pending requests."""

    LEAVE_LIMITS = {
        "Casual Leave": 12,
        "Sick Leave": 10,
        "Annual Leave": 15,
    }

    @staticmethod
    def get_balance(employee_id):
        year = utcnow().year
        balance = {}

        for leave_type, total_days in LeaveBalanceService.LEAVE_LIMITS.items():
            leaves = Leave.query.filter(
                Leave.employee_id == employee_id,
                Leave.leave_type == leave_type,
                Leave.status.in_([LeaveStatus.APPROVED, LeaveStatus.PENDING]),
                db_extract_year(Leave.start_date) == year,
            ).all()

            used_days = sum(leave.total_days for leave in leaves)

            balance[leave_type] = {
                "total": total_days,
                "used": used_days,
                "remaining": max(total_days - used_days, 0),
            }

        return balance


def db_extract_year(column):
    """Small indirection so the service can be imported without Flask-SQLAlchemy."""
    from app.extensions import db

    return db.extract("year", column)
