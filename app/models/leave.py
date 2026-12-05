from app.extensions import db
from app.utils import utcnow


class Leave(db.Model):

    __tablename__ = "leave_requests"

    __table_args__ = (
        db.Index(
            "ix_leave_employee_status",
            "employee_id",
            "status"
        ),
        db.Index(
            "ix_leave_dates",
            "employee_id",
            "start_date",
            "end_date"
        ),
        db.CheckConstraint(
            "start_date <= end_date",
            name="ck_leave_date_range"
        ),
    )

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    employee_id = db.Column(
        db.Integer,
        db.ForeignKey(
            "employees.id",
            ondelete="CASCADE"
        ),
        nullable=False,
        index=True
    )

    leave_type = db.Column(
        db.Enum(
            "Casual Leave",
            "Sick Leave",
            "Annual Leave",
            "Unpaid Leave",
            name="leave_type_enum"
        ),
        nullable=False
    )

    start_date = db.Column(
        db.Date,
        nullable=False
    )

    end_date = db.Column(
        db.Date,
        nullable=False
    )

    reason = db.Column(
        db.Text,
        nullable=True
    )

    status = db.Column(
        db.Enum(
            "Pending",
            "Approved",
            "Rejected",
            "Cancelled",
            name="leave_status_enum"
        ),
        default="Pending",
        index=True
    )

    approved_by = db.Column(
        db.Integer,
        db.ForeignKey("admins.id"),
        nullable=True
    )

    remarks = db.Column(
        db.Text,
        nullable=True
    )

    created_at = db.Column(
        db.DateTime,
        default=utcnow
    )

    updated_at = db.Column(
        db.DateTime,
        nullable=True,
        default=utcnow,
        onupdate=utcnow,
    )


    employee = db.relationship(
        "Employee",
        back_populates="leave_requests"
    )

    approver = db.relationship("Admin", foreign_keys=[approved_by])

    @property
    def total_days(self):
        """Calculate the total number of leave days."""
        if self.start_date and self.end_date:
            return (self.end_date - self.start_date).days + 1
        return 0

    def __repr__(self):
        return (
            f"<Leave "
            f"{self.id} "
            f"{self.leave_type} "
            f"{self.status}>"
        )
