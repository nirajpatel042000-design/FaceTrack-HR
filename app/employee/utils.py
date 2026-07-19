from app.models import Employee


def generate_employee_code():

    total = Employee.query.count() + 1

    return f"EMP{total:06d}"
