from app.extensions import db
from app.models import Employee
from app.employee.utils import generate_employee_code


class EmployeeService:

    @staticmethod
    def create_employee(form):

        employee = Employee(

            employee_code=generate_employee_code(),

            first_name=form.first_name.data,

            last_name=form.last_name.data,

            email=form.email.data,

            phone=form.phone.data,

            gender=form.gender.data,

            designation=form.designation.data,

            joining_date=form.joining_date.data

        )

        employee.set_password("Employee@123")

        db.session.add(employee)

        db.session.commit()


    @staticmethod
    def update_employee(employee, form):

        employee.first_name = form.first_name.data

        employee.last_name = form.last_name.data

        employee.email = form.email.data

        employee.phone = form.phone.data

        employee.gender = form.gender.data

        employee.designation = form.designation.data

        employee.joining_date = form.joining_date.data

        db.session.commit()


    @staticmethod
    def delete_employee(employee):

        db.session.delete(employee)

        db.session.commit()