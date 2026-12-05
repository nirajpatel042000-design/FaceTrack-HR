"""Leave request and approval workflow tests."""

from datetime import date, timedelta

from app.extensions import db
from app.models import Leave
from app.models.constants import LeaveStatus, LeaveType
from app.utils import utcnow


def _leave_payload(start, end, leave_type=LeaveType.CASUAL, reason="Test leave"):
    return {
        "leave_type": leave_type,
        "start_date": start.isoformat(),
        "end_date": end.isoformat(),
        "reason": reason,
    }


def _year_start(day=1, month=1):
    return date(utcnow().year, month, day)


def test_employee_can_submit_leave(client, employee, login):
    login("EMP000001", "Employee@123")
    start = _year_start(10, 3)
    end = start + timedelta(days=1)

    response = client.post(
        "/leave/create",
        data=_leave_payload(start, end),
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"submitted successfully" in response.data

    request = Leave.query.one()
    assert request.employee_id == employee.id
    assert request.leave_type == LeaveType.CASUAL
    assert request.status == LeaveStatus.PENDING
    assert request.total_days == 2


def test_admin_cannot_submit_leave(client, admin, login):
    login("admin", "Admin@123")
    start = _year_start(10, 3)

    response = client.get("/leave/create", follow_redirects=True)
    assert b"Administrators cannot submit" in response.data

    response = client.post(
        "/leave/create",
        data=_leave_payload(start, start),
        follow_redirects=True,
    )
    assert Leave.query.count() == 0


def test_invalid_leave_type_is_rejected(client, employee, login):
    login("EMP000001", "Employee@123")
    start = _year_start(10, 3)

    response = client.post(
        "/leave/create",
        data=_leave_payload(start, start, leave_type="Holiday"),
        follow_redirects=True,
    )

    assert b"valid leave type" in response.data
    assert Leave.query.count() == 0


def test_end_date_before_start_is_rejected(client, employee, login):
    login("EMP000001", "Employee@123")
    start = _year_start(10, 3)
    end = start - timedelta(days=1)

    response = client.post(
        "/leave/create",
        data=_leave_payload(start, end),
        follow_redirects=True,
    )

    assert b"End date cannot be before start date" in response.data
    assert Leave.query.count() == 0


def test_leave_longer_than_thirty_days_is_rejected(client, employee, login):
    login("EMP000001", "Employee@123")
    start = _year_start(1, 3)
    end = start + timedelta(days=30)

    response = client.post(
        "/leave/create",
        data=_leave_payload(start, end, leave_type=LeaveType.UNPAID),
        follow_redirects=True,
    )

    assert b"cannot exceed 30 days" in response.data
    assert Leave.query.count() == 0


def test_overlapping_leave_is_rejected(client, employee, login):
    login("EMP000001", "Employee@123")
    first_start = _year_start(10, 4)
    first_end = first_start + timedelta(days=2)

    client.post(
        "/leave/create",
        data=_leave_payload(first_start, first_end),
        follow_redirects=True,
    )
    assert Leave.query.count() == 1

    response = client.post(
        "/leave/create",
        data=_leave_payload(first_start + timedelta(days=1), first_end),
        follow_redirects=True,
    )

    assert b"already have a leave request" in response.data
    assert Leave.query.count() == 1


def test_insufficient_balance_is_rejected(client, employee, login):
    login("EMP000001", "Employee@123")
    start = _year_start(1, 6)
    end = start + timedelta(days=12)  # 13 days, casual leave limit is 12

    response = client.post(
        "/leave/create",
        data=_leave_payload(start, end, leave_type=LeaveType.CASUAL),
        follow_redirects=True,
    )

    assert b"Insufficient" in response.data
    assert Leave.query.count() == 0


def _create_leave(employee, start, status=LeaveStatus.PENDING, leave_type=LeaveType.SICK):
    leave = Leave(
        employee_id=employee.id,
        leave_type=leave_type,
        start_date=start,
        end_date=start + timedelta(days=1),
        reason="Seeded for test",
        status=status,
    )
    db.session.add(leave)
    db.session.commit()
    return leave


def test_admin_can_approve_leave(client, admin, employee, login):
    leave = _create_leave(employee, _year_start(5, 7))
    login("admin", "Admin@123")

    response = client.post(
        f"/leave/{leave.id}/approve", follow_redirects=True
    )

    assert response.status_code == 200
    assert b"approved successfully" in response.data
    updated = db.session.get(Leave, leave.id)
    assert updated.status == LeaveStatus.APPROVED
    assert updated.approved_by == admin.id


def test_admin_can_reject_leave(client, admin, employee, login):
    leave = _create_leave(employee, _year_start(5, 8))
    login("admin", "Admin@123")

    response = client.post(f"/leave/{leave.id}/reject", follow_redirects=True)

    assert b"rejected successfully" in response.data
    updated = db.session.get(Leave, leave.id)
    assert updated.status == LeaveStatus.REJECTED
    assert updated.approved_by == admin.id


def test_only_pending_leave_can_be_approved(client, admin, employee, login):
    leave = _create_leave(employee, _year_start(5, 9), status=LeaveStatus.APPROVED)
    login("admin", "Admin@123")

    response = client.post(
        f"/leave/{leave.id}/approve", follow_redirects=True
    )

    assert b"Only pending leave" in response.data
    assert db.session.get(Leave, leave.id).status == LeaveStatus.APPROVED


def test_employee_can_cancel_own_pending_leave(client, employee, login):
    leave = _create_leave(employee, _year_start(5, 10))
    login("EMP000001", "Employee@123")

    response = client.post(
        f"/leave/{leave.id}/cancel", follow_redirects=True
    )

    assert b"cancelled successfully" in response.data
    assert db.session.get(Leave, leave.id).status == LeaveStatus.CANCELLED


def test_employee_cannot_cancel_someone_else_leave(
    client, employee, make_employee, login
):
    other = make_employee(
        employee_code="EMP000002",
        email="other@example.com",
    )
    leave = _create_leave(other, _year_start(5, 11))
    login("EMP000001", "Employee@123")

    response = client.post(
        f"/leave/{leave.id}/cancel", follow_redirects=True
    )

    assert b"not authorized" in response.data
    assert db.session.get(Leave, leave.id).status == LeaveStatus.PENDING


def test_employee_cannot_view_someone_else_leave(
    client, employee, make_employee, login
):
    other = make_employee(
        employee_code="EMP000002",
        email="other@example.com",
    )
    leave = _create_leave(other, _year_start(5, 12))
    login("EMP000001", "Employee@123")

    response = client.get(f"/leave/{leave.id}")

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/leave/")


def test_admin_can_view_any_leave(client, admin, employee, login):
    leave = _create_leave(employee, _year_start(5, 12))
    login("admin", "Admin@123")

    assert client.get(f"/leave/{leave.id}").status_code == 200


def test_leave_details_show_balance(client, employee, login):
    leave = _create_leave(employee, _year_start(5, 2))
    login("EMP000001", "Employee@123")

    response = client.get(f"/leave/{leave.id}")

    assert response.status_code == 200
    assert b"Leave Balance" in response.data or b"Casual Leave" in response.data


def test_list_leave_only_shows_own_requests(
    client, employee, make_employee, login
):
    other = make_employee(
        employee_code="EMP000002",
        email="other@example.com",
    )
    mine = _create_leave(employee, _year_start(5, 1), leave_type=LeaveType.CASUAL)
    theirs = _create_leave(other, _year_start(6, 1), leave_type=LeaveType.ANNUAL)
    login("EMP000001", "Employee@123")

    response = client.get("/leave/")

    assert response.status_code == 200
    assert b"Casual Leave" in response.data
    assert b"Annual Leave" not in response.data
    assert mine.id and theirs.id
