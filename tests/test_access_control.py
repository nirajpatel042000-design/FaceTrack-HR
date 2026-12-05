"""Role-based access control tests."""

import pytest

ANONYMOUS_PROTECTED = [
    "/dashboard/",
    "/employee/",
    "/attendance/",
    "/leave/",
    "/face/recognize",
]

ADMIN_ONLY = [
    "/employee/",
    "/employee/add",
    "/attendance/employees",
    "/attendance/report",
    "/face/",
]


@pytest.mark.parametrize("path", ANONYMOUS_PROTECTED)
def test_anonymous_users_are_redirected_to_login(client, path):
    response = client.get(path)
    assert response.status_code == 302
    assert "/auth/login" in response.headers["Location"]


@pytest.mark.parametrize("path", ADMIN_ONLY)
def test_employees_cannot_access_admin_pages(client, employee, login, path):
    login("EMP000001", "Employee@123")
    response = client.get(path)
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/dashboard/")


@pytest.mark.parametrize("path", ADMIN_ONLY)
def test_admins_can_access_admin_pages(client, admin, login, path):
    login("admin", "Admin@123")
    assert client.get(path).status_code == 200


EMPLOYEE_PAGES = [
    "/dashboard/",
    "/attendance/",
    "/leave/",
    "/leave/create",
    "/face/recognize",
]


@pytest.mark.parametrize("path", EMPLOYEE_PAGES)
def test_employees_can_access_their_pages(client, employee, login, path):
    login("EMP000001", "Employee@123")
    assert client.get(path).status_code == 200


def test_employee_cannot_access_other_employee_profile(client, employee, login):
    login("EMP000001", "Employee@123")
    response = client.get(f"/employee/{employee.id}")
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/dashboard/")


def test_unknown_page_returns_404(client, admin, login):
    login("admin", "Admin@123")
    assert client.get("/does-not-exist").status_code == 404
