"""Authentication and session tests."""

from datetime import timedelta

from app.extensions import db
from app.models import Admin, Employee
from app.utils import utcnow


def test_login_page_renders(client):
    response = client.get("/auth/login")
    assert response.status_code == 200
    assert b"FaceTrack HR" in response.data


def test_admin_can_log_in(client, admin, login):
    response = login("admin", "Admin@123")
    assert response.status_code == 200
    assert b"Dashboard" in response.data

    assert client.get("/dashboard/").status_code == 200


def test_admin_can_log_in_with_email(client, admin, login):
    response = login("admin@example.com", "Admin@123")
    assert response.status_code == 200
    assert b"Dashboard" in response.data


def test_employee_can_log_in_with_code(client, employee, login):
    response = login("EMP000001", "Employee@123")
    assert response.status_code == 200
    assert b"Dashboard" in response.data


def test_invalid_credentials_are_rejected(client, admin, login):
    response = login("admin", "wrong-password")
    assert response.status_code == 200
    assert b"Invalid username or password" in response.data


def test_unknown_username_is_rejected(client, login):
    response = login("nobody", "whatever")
    assert response.status_code == 200
    assert b"Invalid username or password" in response.data


def test_deactivated_employee_cannot_log_in(client, employee, login):
    employee.is_active = False
    db.session.commit()

    response = login("EMP000001", "Employee@123")
    assert response.status_code == 200
    assert b"Invalid username or password" in response.data


def test_employee_account_locks_after_five_failures(client, employee, login):
    for _ in range(5):
        login("EMP000001", "wrong-password")

    db.session.refresh(employee)
    assert employee.failed_login_attempts >= 5
    assert employee.locked_until is not None
    assert employee.locked_until > utcnow()

    # Even the correct password is refused while the account is locked.
    response = login("EMP000001", "Employee@123")
    assert b"Invalid username or password" in response.data


def test_expired_lock_allows_login_again(client, employee, login):
    employee.failed_login_attempts = 5
    employee.locked_until = utcnow() - timedelta(minutes=1)
    db.session.commit()

    response = login("EMP000001", "Employee@123")
    assert response.status_code == 200
    assert b"Dashboard" in response.data


def test_logout_clears_session(client, admin, login):
    login("admin", "Admin@123")
    response = client.get("/auth/logout", follow_redirects=True)
    assert response.status_code == 200
    assert b"Logged out successfully" in response.data

    protected = client.get("/dashboard/")
    assert protected.status_code == 302
    assert "/auth/login" in protected.headers["Location"]


def test_authenticated_user_visiting_login_is_redirected(client, admin, login):
    login("admin", "Admin@123")
    response = client.get("/auth/login")
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/dashboard/")


def test_external_next_redirect_is_ignored(client, admin, login):
    response = login(
        "admin",
        "Admin@123",
        follow_redirects=False,
        query_string="next=https://evil.example.com/phish",
    )
    assert response.status_code == 302
    assert "evil.example.com" not in response.headers["Location"]
    assert response.headers["Location"].endswith("/dashboard/")


def test_internal_next_redirect_is_honoured(client, admin, login):
    response = login(
        "admin",
        "Admin@123",
        follow_redirects=False,
        query_string="next=/employee/",
    )
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/employee/")


def test_users_expose_typed_session_ids(admin, employee):
    # Typed identifiers prevent an employee ID being loaded as an admin.
    assert admin.get_id() == f"admin:{admin.id}"
    assert employee.get_id() == f"employee:{employee.id}"


def test_user_loader_rejects_legacy_numeric_ids(app):
    with app.app_context():
        loader = app.login_manager._user_callback
        assert loader(str(1)) is None
