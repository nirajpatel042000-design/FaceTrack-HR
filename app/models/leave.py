from datetime import datetime

from app.extensions import db


class Leave(db.Model):

    __tablename__ = "leave_requests"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    employee_id = db.Column(
        db.Integer,
        db.ForeignKey("employees.id"),
        nullable=False
    )

    leave_type = db.Column(
        db.String(50),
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
        db.String(20),
        default="Pending"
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

    updated_at = db.Column(
        db.DateTime,
        nullable=True
    )


    employee = db.relationship(
        "Employee",
        back_populates="leave_requests"
    )

    def __repr__(self):

        return f"<Leave {self.id}>"