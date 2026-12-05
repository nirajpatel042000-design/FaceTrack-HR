from app.extensions import db
from app.utils import utcnow


class Department(db.Model):
    __tablename__ = "departments"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    department_code = db.Column(
        db.String(10),
        unique=True,
        nullable=True
    )

    name = db.Column(
        db.String(100),
        unique=True,
        nullable=False
    )

    description = db.Column(
        db.Text,
        nullable=True
    )

    manager_name = db.Column(
        db.String(100),
        nullable=True
    )

    created_at = db.Column(
        db.DateTime,
        default=utcnow
    )

    updated_at = db.Column(
        db.DateTime,
        default=utcnow,
        onupdate=utcnow
    )

    employees = db.relationship(
        "Employee",
        backref="department",
        lazy=True,
        cascade="save-update"
    )

    def __repr__(self):
        return f"<Department {self.name}>"