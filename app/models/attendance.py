from datetime import datetime

from app.extensions import db


class Attendance(db.Model):

    __tablename__ = "attendance"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    employee_id = db.Column(
        db.Integer,
        db.ForeignKey("employees.id"),
        nullable=False
    )

    attendance_date = db.Column(
        db.Date,
        nullable=False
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
        db.Float,
        nullable=True
    )

    status = db.Column(
        db.String(20),
        default="Present"
    )

    employee = db.relationship(
        "Employee",
        back_populates="attendance_records"
    )

    def __repr__(self):

        return f"<Attendance {self.employee_id}>"