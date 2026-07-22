from datetime import datetime, timezone

from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

from app.extensions import db


class Employee(UserMixin, db.Model):
    __tablename__ = "employees"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    employee_code = db.Column(
        db.String(20),
        unique=True,
        nullable=False
    )

    first_name = db.Column(
        db.String(50),
        nullable=False
    )

    last_name = db.Column(
        db.String(50),
        nullable=False
    )

    email = db.Column(
        db.String(120),
        unique=True,
        nullable=False
    )

    phone = db.Column(
        db.String(15),
        nullable=True
    )

    password_hash = db.Column(
        db.String(255),
        nullable=False
    )

    gender = db.Column(
        db.String(20),
        nullable=True
    )

    date_of_birth = db.Column(
        db.Date,
        nullable=True
    )

    address = db.Column(
        db.String(255),
        nullable=True
    )

    emergency_contact = db.Column(
        db.String(20),
        nullable=True
    )

    employment_type = db.Column(
        db.String(50),
        default="Full-Time"
    )

    department_id = db.Column(
        db.Integer,
        db.ForeignKey(
            "departments.id",
            ondelete="SET NULL"
        ),
        nullable=True
    )

    designation = db.Column(
        db.String(100),
        nullable=True
    )

    shift = db.Column(
        db.String(50),
        nullable=True
    )

    joining_date = db.Column(
        db.Date,
        nullable=True
    )

    profile_photo = db.Column(
        db.String(255),
        nullable=True
    )

    face_data_path = db.Column(
        db.String(255),
        nullable=True
    )

    _is_active = db.Column(
        "is_active",
        db.Boolean,
        default=True
    )

    failed_login_attempts = db.Column(
        db.Integer,
        default=0
    )

    locked_until = db.Column(
        db.DateTime,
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

    # -----------------------------
    # Relationships
    # -----------------------------

    attendance_records = db.relationship(
        "Attendance",
        back_populates="employee",
        cascade="all, delete-orphan",
        lazy=True
    )

    leave_requests = db.relationship(
        "Leave",
        back_populates="employee",
        cascade="all, delete-orphan",
        lazy=True
    )

    # -----------------------------
    # Flask-Login
    # -----------------------------

    @property
    def is_active(self):
        return self._is_active

    @is_active.setter
    def is_active(self, value):
        self._is_active = value

    @property
    def role(self):
        return "employee"

    def get_id(self):
        return f"employee:{self.id}"

    # -----------------------------
    # Password
    # -----------------------------

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(
            self.password_hash,
            password
        )

    # -----------------------------
    # Helpers
    # -----------------------------

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}".strip()

    def __repr__(self):
        return (
            f"<Employee "
            f"{self.employee_code} "
            f"{self.full_name}>"
        )