import csv
import io

from flask import Response, flash, redirect, render_template, request, url_for
from flask_login import login_required

from app.auth.decorators import admin_required
from app.employee import employee
from app.employee.forms import EmployeeForm
from app.employee.services import EmployeeService
from app.extensions import db
from app.models import Department, Employee
from app.models.constants import AttendanceStatus
from app.services.audit_service import AuditService


def employee_form():
    form = EmployeeForm()
    form.department_id.choices = [(0, "No department")] + [
        (department.id, department.name)
        for department in Department.query.order_by(Department.name).all()
    ]
    return form


def _page_args():
    page = max(request.args.get("page", 1, type=int), 1)
    per_page = min(max(request.args.get("per_page", 20, type=int), 1), 100)
    return page, per_page


@employee.route("/")
@login_required
@admin_required
def list_employee():
    page, per_page = _page_args()
    pagination = Employee.query.order_by(Employee.id.desc()).paginate(
        page=page,
        per_page=per_page,
        error_out=False,
    )
    return render_template(
        "employee/list.html",
        employees=pagination.items,
        pagination=pagination,
    )


@employee.route("/export")
@login_required
@admin_required
def export_employees():
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "Employee Code",
            "First Name",
            "Last Name",
            "Email",
            "Phone",
            "Department",
            "Designation",
            "Status",
        ]
    )
    for item in Employee.query.order_by(Employee.id).all():
        writer.writerow(
            [
                item.employee_code,
                item.first_name,
                item.last_name,
                item.email,
                item.phone or "",
                item.department.name if item.department else "",
                item.designation or "",
                "Active" if item.is_active else "Inactive",
            ]
        )
    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={
            "Content-Disposition": "attachment; filename=employees.csv"
        },
    )


@employee.route("/add", methods=["GET", "POST"])
@login_required
@admin_required
def add_employee():
    form = employee_form()
    if form.validate_on_submit():
        employee_obj, error = EmployeeService.create_employee(form)
        if error:
            flash(f"Failed to add employee: {error}", "danger")
        else:
            AuditService.log(
                f"Created employee {employee_obj.employee_code}",
                "Employee",
            )
            flash("Employee added successfully.", "success")
        return redirect(url_for("employee.list_employee"))
    return render_template("employee/add.html", form=form)


@employee.route("/edit/<int:employee_id>", methods=["GET", "POST"])
@login_required
@admin_required
def edit_employee(employee_id):
    employee_obj = db.get_or_404(Employee, employee_id)
    form = employee_form()

    if request.method == "GET":
        form.process(obj=employee_obj)

    if form.validate_on_submit():
        success, error = EmployeeService.update_employee(employee_obj, form)
        if error:
            flash(f"Failed to update employee: {error}", "danger")
        else:
            AuditService.log(
                f"Updated employee {employee_obj.employee_code}",
                "Employee",
            )
            flash("Employee updated successfully.", "success")
            return redirect(url_for("employee.list_employee"))

    return render_template(
        "employee/edit.html",
        form=form,
        employee=employee_obj,
    )


@employee.route("/<int:employee_id>")
@login_required
@admin_required
def employee_details(employee_id):
    employee_obj = db.get_or_404(Employee, employee_id)

    attendance_records = employee_obj.attendance_records
    completed_records = [
        record for record in attendance_records if record.working_hours is not None
    ]
    attendance_summary = {
        "total": len(attendance_records),
        "present": sum(
            1
            for record in attendance_records
            if record.status == AttendanceStatus.PRESENT
        ),
        "late": sum(
            1
            for record in attendance_records
            if record.status == AttendanceStatus.LATE
        ),
        "absent": sum(
            1
            for record in attendance_records
            if record.status == AttendanceStatus.ABSENT
        ),
        "average_hours": round(
            sum(float(record.working_hours) for record in completed_records)
            / len(completed_records),
            2,
        )
        if completed_records
        else 0,
    }
    leave_summary = {
        "total": len(employee_obj.leave_requests),
        "pending": sum(
            1 for record in employee_obj.leave_requests if record.status == "Pending"
        ),
        "approved": sum(
            1 for record in employee_obj.leave_requests if record.status == "Approved"
        ),
    }
    return render_template(
        "employee/details.html",
        employee=employee_obj,
        attendance_summary=attendance_summary,
        leave_summary=leave_summary,
    )


@employee.route("/delete/<int:employee_id>", methods=["POST"])
@login_required
@admin_required
def delete_employee(employee_id):
    employee_obj = db.get_or_404(Employee, employee_id)
    emp_code = employee_obj.employee_code
    success, error = EmployeeService.delete_employee(employee_obj)
    if error:
        flash(f"Failed to deactivate employee: {error}", "danger")
    else:
        AuditService.log(f"Deactivated employee {emp_code}", "Employee")
        flash("Employee deactivated successfully.", "success")
    return redirect(url_for("employee.list_employee"))


@employee.route("/activate/<int:employee_id>", methods=["POST"])
@login_required
@admin_required
def activate_employee(employee_id):
    employee_obj = db.get_or_404(Employee, employee_id)
    emp_code = employee_obj.employee_code
    success, error = EmployeeService.activate_employee(employee_obj)
    if error:
        flash(f"Failed to reactivate employee: {error}", "danger")
    else:
        AuditService.log(f"Reactivated employee {emp_code}", "Employee")
        flash("Employee reactivated successfully.", "success")
    return redirect(url_for("employee.list_employee"))
