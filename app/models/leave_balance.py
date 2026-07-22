from datetime import datetime

from app.extensions import db


class LeaveBalance(db.Model):
    """Persistent leave balance for each employee.

    Faster than computing dynamically from leave_requests every time.
    Used by LeaveBalanceService for lookups and updated when leave
    requests are approved/cancelled.
    """

    __tablename__ = "leave_balances"

    __table_args__ = (
        db.UniqueConstraint(
            "employee_id",
            "leave_type",
            name="uq_employee_leave_type"
        ),
    )

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    employee_id = db.Column(
        db.Integer,
        db.ForeignKey("employees.id"),
        nullable=False,
        index=True
    )

    leave_type = db.Column(
        db.String(50),
        nullable=False
    )

    total_days = db.Column(
        db.Integer,
        nullable=False,
        default=0
    )

    used_days = db.Column(
        db.Integer,
        nullable=False,
        default=0
    )

    remaining_days = db.Column(
        db.Integer,
        nullable=False,
        default=0
    )

    year = db.Column(
        db.Integer,
        nullable=False,
        default=lambda: datetime.utcnow().year
    )

    updated_at = db.Column(
        db.DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow
    )

    employee = db.relationship(
        "Employee",
        backref=db.backref(
            "leave_balances",
            lazy="dynamic"
        )
    )

    def __repr__(self):
        return (
            f"<LeaveBalance "
            f"emp={self.employee_id} "
            f"{self.leave_type} "
            f"{self.remaining_days}/{self.total_days}>"
        )

