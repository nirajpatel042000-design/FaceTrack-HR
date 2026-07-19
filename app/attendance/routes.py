from datetime import date, datetime

from flask import (
    render_template,
    redirect,
    url_for,
    flash,
    request
)

from flask_login import login_required

from app.attendance import attendance
from app.extensions import db
from app.models import Attendance, Employee

@attendance.route("/")
@login_required
def list_attendance():

    employee_id = request.args.get(
        "employee_id",
        type=int
    )

    attendance_date = request.args.get(
        "attendance_date"
    )

    page = request.args.get(
        "page",
        1,
        type=int
    )

    query = Attendance.query

    if employee_id:

        query = query.filter(
            Attendance.employee_id == employee_id
        )

    if attendance_date:

        query = query.filter(
            Attendance.attendance_date == attendance_date
        )

    total_records = query.count()

    present_count = query.filter(
        Attendance.status == "Present"
    ).count()

    checked_out_count = query.filter(
        Attendance.check_out.isnot(None)
    ).count()

    currently_working = query.filter(
        Attendance.check_in.isnot(None),
        Attendance.check_out.is_(None)
    ).count()

    pagination = query.order_by(
        Attendance.attendance_date.desc()
    ).paginate(
        page=page,
        per_page=10,
        error_out=False
    )

    employees = Employee.query.order_by(
        Employee.first_name
    ).all()

    return render_template(
        "attendance/list.html",

        records=pagination.items,

        pagination=pagination,

        employees=employees,

        selected_employee=employee_id,

        selected_date=attendance_date,

        total_records=total_records,

        present_count=present_count,

        checked_out_count=checked_out_count,

        currently_working=currently_working
    )


@attendance.route("/employees")
@login_required
def employees():

    employees = Employee.query.all()

    today = date.today()

    today_records = Attendance.query.filter_by(
        attendance_date=today
    ).all()

    attendance_map = {
        record.employee_id: record
        for record in today_records
    }

    return render_template(
        "attendance/employees.html",
        employees=employees,
        attendance_map=attendance_map,
        current_date=today
    )


@attendance.route(
    "/check-in/<int:employee_id>",
    methods=["POST"]
)
@login_required
def check_in(employee_id):

    employee = Employee.query.get_or_404(employee_id)

    today = date.today()

    existing_attendance = Attendance.query.filter_by(
        employee_id=employee.id,
        attendance_date=today
    ).first()

    if existing_attendance:

        flash(
            "Employee has already checked in today.",
            "warning"
        )

        return redirect(
            url_for("attendance.employees")
        )

    record = Attendance(
    employee_id=employee.id,
    attendance_date=today,
    check_in=datetime.now(),
    status="Present"
)

    db.session.add(record)

    db.session.commit()

    flash(
        "Employee Checked In Successfully",
        "success"
    )

    return redirect(
        url_for("attendance.employees")
    )


@attendance.route(
    "/check-out/<int:employee_id>",
    methods=["POST"]
)
@login_required
def check_out(employee_id):

    employee = Employee.query.get_or_404(
        employee_id
    )

    today = date.today()

    record = Attendance.query.filter_by(
        employee_id=employee.id,
        attendance_date=today
    ).first()

    if not record:

        flash(
            "Employee has not checked in today.",
            "warning"
        )

        return redirect(
            url_for("attendance.employees")
        )

    if record.check_out:

        flash(
            "Employee has already checked out.",
            "warning"
        )

        return redirect(
            url_for("attendance.employees")
        )

    record.check_out = datetime.utcnow()

    if record.check_in:

        time_difference = (
            record.check_out - record.check_in
        )

        record.working_hours = (
            time_difference.total_seconds() / 3600
        )

    db.session.commit()

    flash(
        "Employee Checked Out Successfully",
        "success"
    )

    return redirect(
        url_for("attendance.employees")
    )