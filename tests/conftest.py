"""Shared pytest fixtures for the FaceTrack-HR test suite."""

from datetime import date

import pytest

from app import create_app
from app.extensions import db
from app.models import Admin, Department, Employee


@pytest.fixture
def app(tmp_path):
    """Create an application with an isolated in-memory database."""
    application = create_app("testing")
    # Keep biometric/test artefacts out of the repository instance folder.
    application.instance_path = str(tmp_path)

    with application.app_context():
        db.create_all()
        yield application
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def admin(app):
    admin = Admin(username="admin", email="admin@example.com")
    admin.set_password("Admin@123")
    db.session.add(admin)
    db.session.commit()
    return admin


@pytest.fixture
def department(app):
    department = Department(
        department_code="ENG",
        name="Engineering",
        description="Product engineering",
    )
    db.session.add(department)
    db.session.commit()
    return department


def _make_employee(department_id=None, **overrides):
    data = {
        "employee_code": "EMP000001",
        "first_name": "Test",
        "last_name": "User",
        "email": "test.user@example.com",
        "department_id": department_id,
        "designation": "Engineer",
        "joining_date": date(2024, 1, 15),
    }
    data.update(overrides)
    employee = Employee(**data)
    employee.set_password("Employee@123")
    db.session.add(employee)
    db.session.commit()
    return employee


@pytest.fixture
def employee(app, department):
    return _make_employee(department_id=department.id)


@pytest.fixture
def make_employee(app):
    """Factory fixture for creating additional employees."""
    def factory(**overrides):
        return _make_employee(**overrides)
    return factory


@pytest.fixture
def login(client):
    """Log in through the real login form."""
    def do_login(username, password, follow_redirects=True, query_string=None):
        url = "/auth/login"
        if query_string:
            url = f"{url}?{query_string}"
        return client.post(
            url,
            data={"username": username, "password": password},
            follow_redirects=follow_redirects,
        )
    return do_login
