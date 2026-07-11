from datetime import datetime

from app import db


class Attendance(db.Model):
    __tablename__ = "attendance"

    id = db.Column(db.Integer, primary_key=True)

    employee_id = db.Column(
        db.Integer,
        db.ForeignKey("employees.id"),
        nullable=False
    )

    attendance_date = db.Column(
        db.Date,
        nullable=False
    )

    check_in = db.Column(db.DateTime)

    check_out = db.Column(db.DateTime)

    working_hours = db.Column(db.Float)

    status = db.Column(
        db.String(20),
        default="Present"
    )

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )

    def __repr__(self):
        return f"<Attendance {self.employee_id}>"