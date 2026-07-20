from app import create_app
from app.extensions import db
from app.models import Employee


app = create_app()

with app.app_context():

    employee = Employee.query.filter_by(
        email="employee@example.com"
    ).first()

    if employee:

        employee.set_password("123456")

        db.session.commit()

        print("Employee password updated successfully.")

    else:

        print("Employee not found.")