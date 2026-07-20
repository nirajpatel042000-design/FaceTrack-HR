from datetime import datetime

from flask_login import UserMixin

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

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
        db.String(15)
    )


    password_hash = db.Column(
        db.String(255),
        nullable=False
    )


    gender = db.Column(
        db.String(10)
    )


    date_of_birth = db.Column(
        db.Date
    )


    address = db.Column(
        db.Text
    )


    emergency_contact = db.Column(
        db.String(15)
    )


    employment_type = db.Column(
        db.String(20),
        default="Full-Time"
    )


    department_id = db.Column(
        db.Integer,
        db.ForeignKey(
            "departments.id"
        ),
        nullable=True
    )


    designation = db.Column(
        db.String(100)
    )


    shift = db.Column(
        db.String(50)
    )


    joining_date = db.Column(
        db.Date
    )


    profile_photo = db.Column(
        db.String(255)
    )


    face_data_path = db.Column(
        db.String(255)
    )


    is_active = db.Column(
        db.Boolean,
        default=True
    )


    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )


    updated_at = db.Column(
        db.DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow
    )


    # Relationships

    attendance_records = db.relationship(

        "Attendance",

        back_populates="employee",

        cascade="all, delete-orphan"

    )


    leave_requests = db.relationship(

        "Leave",

        back_populates="employee",

        cascade="all, delete-orphan"

    )


    # Password methods

    def set_password(self, password):

        self.password_hash = generate_password_hash(

            password

        )


    def check_password(self, password):

        return check_password_hash(

            self.password_hash,

            password

        )


    @property
    def full_name(self):

        return " ".join(

            filter(

                None,

                [

                    self.first_name,

                    self.last_name

                ]

            )

        )


    def __repr__(self):

        return f"<Employee {self.employee_code}>"