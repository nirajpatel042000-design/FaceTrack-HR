"""Attendance service and route tests."""

from datetime import date

from app.attendance.services import AttendanceService
from app.extensions import db
from app.models import Attendance, Employee
from app.models.constants import AttendanceStatus


def test_check_in_creates_record(app, employee):
    result = AttendanceService.check_in(employee.id)

    assert result["success"] is True
    record = Attendance.query.filter_by(
        employee_id=employee.id, attendance_date=date.today()
    ).one()
    assert record.check_in is not None
    assert record.status in {AttendanceStatus.PRESENT, AttendanceStatus.LATE}
    assert record.attendance_method == "Manual"


def test_duplicate_check_in_is_rejected(app, employee):
    AttendanceService.check_in(employee.id)
    result = AttendanceService.check_in(employee.id)

    assert result["success"] is False
    assert "Already checked in" in result["message"]
    assert Attendance.query.count() == 1


def test_check_out_after_check_in(app, employee):
    AttendanceService.check_in(employee.id)
    result = AttendanceService.check_out(employee.id)

    assert result["success"] is True
    record = Attendance.query.filter_by(employee_id=employee.id).one()
    assert record.check_out is not None
    assert float(record.working_hours) >= 0


def test_check_out_without_check_in_fails(app, employee):
    result = AttendanceService.check_out(employee.id)

    assert result["success"] is False
    assert "Check in first" in result["message"]
    assert Attendance.query.count() == 0


def test_deactivated_employee_cannot_check_in(app, employee):
    employee.is_active = False
    db.session.commit()

    result = AttendanceService.check_in(employee.id)

    assert result["success"] is False
    assert "deactivated" in result["message"].lower()


def test_face_check_in_requires_registered_face(app, employee):
    result = AttendanceService.check_in(employee.id, require_face=True)

    assert result["success"] is False
    assert "Face not registered" in result["message"]


def test_absent_placeholders_are_created(app, employee):
    created = AttendanceService.mark_absent_employees()

    assert created == 1
    record = Attendance.query.filter_by(employee_id=employee.id).one()
    assert record.status == AttendanceStatus.ABSENT


def test_approved_leave_is_marked_on_leave(app, employee, make_employee):
    from app.models import Leave
    from app.models.constants import LeaveStatus, LeaveType

    on_leave = make_employee(
        employee_code="EMP000002",
        email="on.leave@example.com",
    )
    today = date.today()
    db.session.add(
        Leave(
            employee_id=on_leave.id,
            leave_type=LeaveType.CASUAL,
            start_date=today,
            end_date=today,
            status=LeaveStatus.APPROVED,
        )
    )
    db.session.commit()

    AttendanceService.mark_absent_employees()

    on_leave_record = Attendance.query.filter_by(employee_id=on_leave.id).one()
    absent_record = Attendance.query.filter_by(employee_id=employee.id).one()
    assert on_leave_record.status == AttendanceStatus.LEAVE
    assert absent_record.status == AttendanceStatus.ABSENT


def test_mark_absent_does_not_duplicate_records(app, employee):
    AttendanceService.check_in(employee.id)
    created = AttendanceService.mark_absent_employees()

    assert created == 0
    assert Attendance.query.count() == 1


def test_employee_checks_in_through_route(client, employee, login):
    login("EMP000001", "Employee@123")
    response = client.post("/attendance/check-in", follow_redirects=True)

    assert response.status_code == 200
    assert b"Check-in successful" in response.data
    assert Attendance.query.filter_by(employee_id=employee.id).count() == 1


def test_employee_cannot_check_in_another_employee(
    client, employee, make_employee, login
):
    other = make_employee(
        employee_code="EMP000002",
        email="other@example.com",
    )
    login("EMP000001", "Employee@123")
    client.post(
        "/attendance/check-in",
        data={"employee_id": str(other.id)},
        follow_redirects=True,
    )

    assert Attendance.query.filter_by(employee_id=employee.id).count() == 1
    assert Attendance.query.filter_by(employee_id=other.id).count() == 0


def test_admin_can_check_in_another_employee(client, admin, employee, login):
    login("admin", "Admin@123")
    response = client.post(
        "/attendance/check-in",
        data={"employee_id": str(employee.id)},
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"Check-in successful" in response.data
    assert Attendance.query.filter_by(employee_id=employee.id).count() == 1


def test_attendance_details_permissions(
    client, employee, make_employee, login
):
    login("EMP000001", "Employee@123")
    AttendanceService.check_in(employee.id)
    record = Attendance.query.filter_by(employee_id=employee.id).one()

    assert client.get(f"/attendance/{record.id}").status_code == 200

    other = make_employee(
        employee_code="EMP000002",
        email="other@example.com",
    )
    AttendanceService.check_in(other.id)
    other_record = Attendance.query.filter_by(employee_id=other.id).one()

    response = client.get(f"/attendance/{other_record.id}")
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/attendance/")


def test_admin_can_view_any_attendance(client, admin, employee, login):
    AttendanceService.check_in(employee.id)
    record = Attendance.query.filter_by(employee_id=employee.id).one()

    login("admin", "Admin@123")
    assert client.get(f"/attendance/{record.id}").status_code == 200


def test_attendance_report_and_exports(client, admin, employee, login):
    AttendanceService.check_in(employee.id)
    login("admin", "Admin@123")

    assert client.get("/attendance/report").status_code == 200

    csv_response = client.get("/attendance/report?export=csv")
    assert csv_response.status_code == 200
    assert csv_response.mimetype == "text/csv"

    excel_response = client.get("/attendance/report?export=excel")
    assert excel_response.status_code == 200
    assert "spreadsheetml" in excel_response.mimetype

    pdf_response = client.get("/attendance/report?export=pdf")
    assert pdf_response.status_code == 200
    assert pdf_response.mimetype == "application/pdf"


def test_invalid_report_date_shows_error(client, admin, login):
    login("admin", "Admin@123")
    response = client.get(
        "/attendance/report?date_from=not-a-date",
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"Invalid" in response.data
