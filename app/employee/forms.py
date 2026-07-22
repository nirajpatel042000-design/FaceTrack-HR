from flask_wtf import FlaskForm
from wtforms import (
    StringField,
    SelectField,
    DateField,
    SubmitField
)
from wtforms.validators import DataRequired, Email


class EmployeeForm(FlaskForm):

    department_id = SelectField(
        "Department",
        coerce=int,
        choices=[(0, "No department")],
        default=0
    )

    first_name = StringField(
        "First Name",
        validators=[DataRequired()]
    )

    last_name = StringField(
        "Last Name",
        validators=[DataRequired()]
    )

    email = StringField(
        "Email",
        validators=[
            DataRequired(),
            Email()
        ]
    )

    phone = StringField("Phone")

    gender = SelectField(
        "Gender",
        choices=[
            ("Male", "Male"),
            ("Female", "Female"),
            ("Other", "Other")
        ]
    )

    designation = StringField("Designation")

    joining_date = DateField(
        "Joining Date",
        format="%Y-%m-%d"
    )

    submit = SubmitField("Save Employee")
