from datetime import datetime, timezone

from app.extensions import db


class Attendance(db.Model):

    __tablename__ = "attendance"

    __table_args__ = (
        db.UniqueConstraint(
            "employee_id",
            "attendance_date",
            name="uq_employee_attendance"
        ),
        db.Index(
            "ix_attendance_lookup",
            "employee_id",
            "attendance_date",
            "status"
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

    attendance_date = db.Column(
        db.Date,
        nullable=False,
        index=True
    )

    check_in = db.Column(
        db.DateTime,
        nullable=True
    )

    check_out = db.Column(
        db.DateTime,
        nullable=True
    )

    working_hours = db.Column(
        db.Numeric(5, 2),
        nullable=True
    )

    status = db.Column(
        db.String(20),
        default="Present",
        index=True
    )

    attendance_method = db.Column(
        db.Enum(
            "Manual",
            "Face Recognition",
            name="attendance_method_enum"
        ),
        default="Manual"
    )

    location = db.Column(
        db.String(150),
        nullable=True
    )

    created_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc)
    )

    updated_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc)
    )

    employee = db.relationship(
        "Employee",
        back_populates="attendance_records"
    )

    def __repr__(self):
        return (
            f"<Attendance "
            f"{self.employee.full_name if self.employee else '?'} "
            f"{self.attendance_date}>"
        )
