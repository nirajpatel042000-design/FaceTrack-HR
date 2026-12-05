"""Employee management tests."""

from app.config import DEFAULT_EMPLOYEE_PASSWORD
from app.extensions import db
from app.models import Employee


def _employee_form(**overrides):
    data = {
        "department_id": "0",
        "first_name": "New",
        "last_name": "Hire",
        "email": "new.hire@example.com",
        "phone": "555-0100",
        "gender": "Female",
        "designation": "Analyst",
        "joining_date": "2025-02-01",
    }
    data.update(overrides)
    return data


def test_admin_can_create_employee(client, admin, login, department):
    login("admin", "Admin@123")
    response = client.post(
        "/employee/add",
        data=_employee_form(department_id=str(department.id)),
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"Employee added successfully" in response.data

    created = Employee.query.filter_by(email="new.hire@example.com").first()
    assert created is not None
    assert created.employee_code.startswith("EMP")
    assert created.department_id == department.id
    assert created.check_password(DEFAULT_EMPLOYEE_PASSWORD)


def test_employee_code_is_sequential(client, admin, employee, login):
    login("admin", "Admin@123")
    client.post("/employee/add", data=_employee_form(), follow_redirects=True)

    second = Employee.query.filter_by(email="new.hire@example.com").first()
    assert second.employee_code == "EMP000002"


def test_duplicate_email_is_rejected(client, admin, employee, login):
    login("admin", "Admin@123")
    response = client.post(
        "/employee/add",
        data=_employee_form(email=employee.email),
        follow_redirects=True,
    )

    assert b"already exists" in response.data
    assert Employee.query.count() == 1


def test_invalid_email_is_rejected_by_form(client, admin, login):
    login("admin", "Admin@123")
    response = client.post(
        "/employee/add",
        data=_employee_form(email="not-an-email"),
    )

    assert response.status_code == 200
    assert Employee.query.count() == 0


def test_admin_can_update_employee(client, admin, employee, login):
    login("admin", "Admin@123")
    response = client.post(
        f"/employee/edit/{employee.id}",
        data=_employee_form(
            first_name="Updated",
            last_name="Name",
            email=employee.email,
            designation="Senior Analyst",
        ),
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"Employee updated successfully" in response.data

    updated = db.session.get(Employee, employee.id)
    assert updated.first_name == "Updated"
    assert updated.designation == "Senior Analyst"


def test_edit_duplicate_email_is_rejected(client, admin, employee, make_employee, login):
    other = make_employee(
        employee_code="EMP000002",
        email="other@example.com",
    )
    login("admin", "Admin@123")
    response = client.post(
        f"/employee/edit/{employee.id}",
        data=_employee_form(email=other.email),
        follow_redirects=True,
    )

    assert b"already exists" in response.data
    assert db.session.get(Employee, employee.id).email == "test.user@example.com"


def test_deactivate_and_reactivate_employee(client, admin, employee, login):
    login("admin", "Admin@123")

    response = client.post(
        f"/employee/delete/{employee.id}", follow_redirects=True
    )
    assert b"deactivated successfully" in response.data
    assert db.session.get(Employee, employee.id).is_active is False

    response = client.post(
        f"/employee/activate/{employee.id}", follow_redirects=True
    )
    assert b"reactivated successfully" in response.data
    assert db.session.get(Employee, employee.id).is_active is True


def test_employee_details_page(client, admin, employee, login):
    login("admin", "Admin@123")
    response = client.get(f"/employee/{employee.id}")

    assert response.status_code == 200
    assert employee.full_name.encode() in response.data
    assert employee.employee_code.encode() in response.data


def test_employee_list_paginates(client, admin, employee, login):
    login("admin", "Admin@123")
    response = client.get("/employee/?per_page=1")
    assert response.status_code == 200
    assert employee.employee_code.encode() in response.data


def test_export_employees_csv(client, admin, employee, login):
    login("admin", "Admin@123")
    response = client.get("/employee/export")

    assert response.status_code == 200
    assert response.mimetype == "text/csv"
    assert "attachment" in response.headers["Content-Disposition"]
    assert employee.employee_code.encode() in response.data
    assert b"Employee Code" in response.data
