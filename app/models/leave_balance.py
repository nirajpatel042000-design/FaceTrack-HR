from app.extensions import db
from app.utils import utcnow


class LeaveBalance(db.Model):
    """Persistent leave balance for each employee.

    The current UI derives balances dynamically from leave requests, but this
    model is kept for deployments that need historical, per-year balances.
    """

    __tablename__ = "leave_balances"

    __table_args__ = (
        db.UniqueConstraint(
            "employee_id",
            "leave_type",
            "year",
            name="uq_employee_leave_type_year",
        ),
    )

    id = db.Column(db.Integer, primary_key=True)

    employee_id = db.Column(
        db.Integer,
        db.ForeignKey("employees.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    leave_type = db.Column(db.String(50), nullable=False)

    total_days = db.Column(db.Integer, nullable=False, default=0)

    used_days = db.Column(db.Integer, nullable=False, default=0)

    remaining_days = db.Column(db.Integer, nullable=False, default=0)

    year = db.Column(db.Integer, nullable=False, default=lambda: utcnow().year)

    updated_at = db.Column(
        db.DateTime,
        default=utcnow,
        onupdate=utcnow,
    )

    employee = db.relationship(
        "Employee",
        backref=db.backref("leave_balances", lazy="dynamic"),
    )

    def __repr__(self):
        return (
            f"<LeaveBalance emp={self.employee_id} {self.leave_type} "
            f"{self.remaining_days}/{self.total_days}>"
        )
