from flask import (
    render_template,
    redirect,
    url_for,
    flash,
    request,
    Response,
    send_file,
    current_app
)
from flask_login import login_required, current_user

from app.auth.decorators import admin_required
from datetime import date
import csv
import io
from openpyxl import Workbook
from reportlab.lib import colors
from reportlab.lib.pagesizes import landscape, letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Spacer, Table, TableStyle, Paragraph
from sqlalchemy.orm import joinedload

from app.attendance import attendance
from app.extensions import db
from app.models import Attendance, Employee, Department
from app.attendance.services import AttendanceService
from app.models.constants import AttendanceStatus


def _report_query():
    """Build the filtered attendance query shared by the screen and exports."""
    employee_id = request.args.get("employee_id", type=int)
    department_id = request.args.get("department_id", type=int)
    month = request.args.get("month", type=int)
    year = request.args.get("year", type=int)
    date_from = request.args.get("date_from")
    date_to = request.args.get("date_to")
    status_filter = request.args.get("status")

    query = Attendance.query.join(
    Employee,
    Attendance.employee_id == Employee.id
).options(
        joinedload(Attendance.employee).joinedload(Employee.department)
    )

    if employee_id:
        query = query.filter(Attendance.employee_id == employee_id)
    if department_id:
        query = query.filter(Employee.department_id == department_id)
    if month:
        query = query.filter(db.extract("month", Attendance.attendance_date) == month)
    if year:
        query = query.filter(db.extract("year", Attendance.attendance_date) == year)
    if date_from:
        parsed_from, err = AttendanceService.validate_date(date_from, "Start date")
        if parsed_from:
            query = query.filter(Attendance.attendance_date >= parsed_from)
        elif err:
            flash(err, "danger")
    if date_to:
        parsed_to, err = AttendanceService.validate_date(date_to, "End date")
        if parsed_to:
            query = query.filter(Attendance.attendance_date <= parsed_to)
        elif err:
            flash(err, "danger")
    if status_filter:
        query = query.filter(Attendance.status == status_filter)

    filters = {
        "employee_id": employee_id, "department_id": department_id,
        "month": month, "year": year, "date_from": date_from,
        "date_to": date_to, "status": status_filter,
    }
    return query.order_by(Attendance.attendance_date.desc()).all(), filters


def _report_rows(records):
    return [[
        record.employee.full_name if record.employee else "-",
        record.employee.employee_code if record.employee else "-",
        record.attendance_date.strftime("%Y-%m-%d"),
        record.check_in.strftime("%H:%M:%S") if record.check_in else "-",
        record.check_out.strftime("%H:%M:%S") if record.check_out else "-",
        f"{record.working_hours:.2f}" if record.working_hours is not None else "-",
        record.status or "-",
        record.attendance_method or "Manual",
    ] for record in records]


def _export_report(records, export_format):
    headers = ["Employee", "Code", "Date", "Check In", "Check Out", "Hours", "Status", "Method"]
    rows = _report_rows(records)

    if export_format == "csv":
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(headers)
        writer.writerows(rows)
        return Response(
            output.getvalue(), mimetype="text/csv",
            headers={"Content-Disposition": "attachment; filename=attendance-report.csv"}
        )

    if export_format == "excel":
        workbook = Workbook()
        worksheet = workbook.active
        worksheet.title = "Attendance Report"
        worksheet.append(headers)
        for row in rows:
            worksheet.append(row)
        for column in worksheet.columns:
            worksheet.column_dimensions[column[0].column_letter].width = max(
                len(str(cell.value or "")) for cell in column
            ) + 2
        output = io.BytesIO()
        workbook.save(output)
        output.seek(0)
        return send_file(
            output,
            as_attachment=True,
            download_name="attendance-report.xlsx",
            mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )

    output = io.BytesIO()
    document = SimpleDocTemplate(
        output, pagesize=landscape(letter),
        rightMargin=0.35 * inch, leftMargin=0.35 * inch,
        topMargin=0.35 * inch, bottomMargin=0.35 * inch
    )
    styles = getSampleStyleSheet()
    table = Table([headers] + rows, repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#212529")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f1f3f5")]),
    ]))
    document.build([Paragraph("Attendance Report", styles["Title"]), Spacer(1, 0.15 * inch), table])
    output.seek(0)
    return send_file(output, as_attachment=True, download_name="attendance-report.pdf", mimetype="application/pdf")


@attendance.route("/")
@login_required
def list_attendance():

    today = date.today()

    # Statistics for cards
    today_records = Attendance.query.filter(
        Attendance.attendance_date == today
    ).all()

    total_present = sum(1 for r in today_records if r.status == AttendanceStatus.PRESENT)
    total_absent = sum(1 for r in today_records if r.status == AttendanceStatus.ABSENT)
    total_late = sum(1 for r in today_records if r.status == AttendanceStatus.LATE)
    today_check_ins = sum(1 for r in today_records if r.check_in is not None)
    today_check_outs = sum(1 for r in today_records if r.check_out is not None)

    # Average working hours
    hours_list = [r.working_hours for r in today_records if r.working_hours is not None]
    avg_hours = round(sum(hours_list) / len(hours_list), 2) if hours_list else 0

    # Today's record for current user (non-admin)
    today_record = None
    if current_user.role != "admin":
        today_record = Attendance.query.filter_by(
            employee_id=current_user.id,
            attendance_date=today
        ).first()

    # Filter data (for admin)
    employees = Employee.query.filter_by(
    is_active=True
).order_by(Employee.first_name).all()
    departments = Department.query.order_by(Department.name).all()

    # Selected filter values
    selected_employee = request.args.get("employee_id", type=int)
    selected_department = request.args.get("department_id", type=int)
    selected_date = request.args.get("attendance_date")
    selected_status = request.args.get("status")

    parsed_date = None
    if selected_date:
        parsed_date, error = AttendanceService.validate_date(
            selected_date,
            "Attendance date"
        )
        if error:
            flash(error, "danger")

    if current_user.role == "admin":
        query = Attendance.query.join(Employee, Attendance.employee_id == Employee.id)
        if selected_employee:
            query = query.filter(Attendance.employee_id == selected_employee)
        if selected_department:
            query = query.filter(Employee.department_id == selected_department)
        if parsed_date:
            query = query.filter(Attendance.attendance_date == parsed_date)
        if selected_status:
            query = query.filter(Attendance.status == selected_status)
        records = query.order_by(
            Attendance.attendance_date.desc(), Employee.first_name.asc()
        ).all()
    else:
        records = Attendance.query.filter_by(employee_id=current_user.id).order_by(
            Attendance.attendance_date.desc()
        ).all()

    return render_template(
        "attendance/list.html",
        records=records,
        total_present=total_present,
        total_absent=total_absent,
        total_late=total_late,
        avg_hours=avg_hours,
        today_check_ins=today_check_ins,
        today_check_outs=today_check_outs,
        today_record=today_record,
        employees=employees,
        departments=departments,
        selected_employee=selected_employee,
        selected_department=selected_department,
        selected_date=selected_date,
        selected_status=selected_status
    )


@attendance.route("/employees")
@login_required
@admin_required
def employees():

    employees = Employee.query.filter_by(
        is_active=True
    ).order_by(Employee.first_name.asc()).all()

    today = date.today()

    attendance_map = {
        record.employee_id: record
        for record in Attendance.query.filter_by(
            attendance_date=today
        ).all()
    }

    return render_template(
        "attendance/employees.html",
        employees=employees,
        attendance_map=attendance_map
    )


@attendance.route("/report")
@login_required
@admin_required
def attendance_report():

    employees = Employee.query.filter_by(
        is_active=True
    ).order_by(
        Employee.first_name
    ).all()

    departments = Department.query.order_by(
        Department.name
    ).all()

    records, filters = _report_query()

    export_format = request.args.get("export")
    if export_format in {"csv", "excel", "pdf"}:
        return _export_report(records, export_format)

    return render_template(
        "attendance/report.html",
        records=records,
        employees=employees,
        departments=departments,
        selected_employee=filters["employee_id"],
        selected_department=filters["department_id"],
        selected_date_from=filters["date_from"],
        selected_date_to=filters["date_to"],
        selected_month=filters["month"],
        selected_year=filters["year"],
        selected_status=filters["status"]
    )


@attendance.route("/<int:attendance_id>")
@login_required
def attendance_details(attendance_id):

    record = Attendance.query.get_or_404(attendance_id)
    if (
        current_user.role != "admin"
        and record.employee_id != current_user.id
    ):
        flash("Unauthorized.", "danger")
        return redirect(url_for("attendance.list_attendance"))

    return render_template(
        "attendance/details.html",
        attendance=record
    )


@attendance.route("/check-in", methods=["POST"])
@login_required
def check_in():

    current_app.logger.info("Check-in called: %s", request.form)

    employee_id = request.form.get("employee_id", type=int)

    if employee_id and current_user.role == "admin":
        target_id = employee_id
    else:
        target_id = current_user.id

    result = AttendanceService.check_in(target_id, method="Manual")

    flash(result["message"], result["category"])

    if result["success"] and employee_id and current_user.role == "admin":
        return redirect(url_for("attendance.employees"))

    return redirect(url_for("attendance.list_attendance"))


@attendance.route("/check-out", methods=["POST"])
@login_required
def check_out():

    current_app.logger.info("Check-out called: %s", request.form)

    employee_id = request.form.get("employee_id", type=int)

    if employee_id and current_user.role == "admin":
        target_id = employee_id
    else:
        target_id = current_user.id

    result = AttendanceService.check_out(target_id)

    flash(result["message"], result["category"])

    if result["success"] and employee_id and current_user.role == "admin":
        return redirect(url_for("attendance.employees"))

    return redirect(url_for("attendance.list_attendance"))
