from app.models import Admin, Employee


def authenticate_user(username, password):

    admin = Admin.query.filter(
        (Admin.username == username) |
        (Admin.email == username)
    ).first()

    if admin and admin.check_password(password):

        return admin


    employee = Employee.query.filter(
        (Employee.employee_code == username) |
        (Employee.email == username)
    ).first()

    if employee and employee.check_password(password):

        return employee


    return None
