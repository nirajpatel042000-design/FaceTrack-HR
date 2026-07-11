from datetime import datetime

from app import db


class Leave(db.Model):
    __tablename__ = "leave_requests"

    id = db.Column(db.Integer, primary_key=True)

    employee_id = db.Column(
        db.Integer,
        db.ForeignKey("employees.id"),
        nullable=False
    )

    leave_type = db.Column(db.String(50))

    start_date = db.Column(db.Date)

    end_date = db.Column(db.Date)

    reason = db.Column(db.Text)

    status = db.Column(
        db.String(20),
        default="Pending"
    )

    approved_by = db.Column(
        db.Integer,
        db.ForeignKey("admins.id")
    )

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )

    def __repr__(self):
        return f"<Leave {self.id}>"