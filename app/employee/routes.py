from flask import render_template, redirect, url_for, flash, request, current_app
from flask_login import login_required, current_user
from sqlalchemy.orm import joinedload

from app.auth.decorators import admin_required
from app.employee import employee
from app.employee.forms import EmployeeForm
from app.employee.services import EmployeeService
from app.extensions import db
from app.models import (
    Attendance,
    AuditLog,
    Department,
    Employee,
    Leave
)
from app.services.audit_service import AuditService


def employee_form():
    form = EmployeeForm()
    form.department_id.choices = [(0, "No department")] + [
        (department.id, department.name)
        for department in Department.query.order_by(Department.name).all()
    ]
    return form


@employee.route("/")
@login_required
@admin_required
def list_employee():
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 20, type=int)
    pagination = Employee.query.order_by(
        Employee.id.desc()
    ).paginate(
        page=page,
        per_page=per_page,
        error_out=False
    )
    return render_template(
        "employee/list.html",
        employees=pagination.items,
        pagination=pagination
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
            # Audit log
            AuditService.log(
            f"Created employee {employee_obj.employee_code}",
                "Employee"
                        )
            db.session.add(log)
            db.session.commit()
            flash("Employee added successfully.", "success")
        return redirect(url_for("employee.list_employee"))
    return render_template("employee/add.html", form=form)


@employee.route("/edit/<int:employee_id>", methods=["GET", "POST"])
@login_required
@admin_required
def edit_employee(employee_id):
    employee_obj = Employee.query.get_or_404(employee_id)
    form = employee_form()
    if not form.is_submitted():
        form.process(obj=employee_obj)
    if form.validate_on_submit():
        success, error = EmployeeService.update_employee(employee_obj, form)
        if error:
            flash(f"Failed to update employee: {error}", "danger")
        else:
            flash("Employee updated successfully.", "success")
        return redirect(url_for("employee.list_employee"))
    return render_template("employee/edit.html", form=form, employee=employee_obj)


@employee.route("/<int:employee_id>")
@login_required
@admin_required
def employee_details(employee_id):
    employee_obj = Employee.query.options(
        joinedload(Employee.attendance_records),
        joinedload(Employee.leave_requests)
    ).get_or_404(employee_id)

    attendance_records = employee_obj.attendance_records
    completed_records = [
        r for r in attendance_records if r.working_hours is not None
    ]
    attendance_summary = {
        "total": len(attendance_records),
        "present": sum(
            1 for r in attendance_records if r.status == "Present"
        ),
        "late": sum(
            1 for r in attendance_records if r.status == "Late"
        ),
        "absent": sum(
            1 for r in attendance_records if r.status == "Absent"
        ),
        "average_hours": round(
            sum(r.working_hours for r in completed_records) /
            len(completed_records), 2
        ) if completed_records else 0,
    }
    leave_summary = {
        "total": len(employee_obj.leave_requests),
        "pending": sum(
            1 for r in employee_obj.leave_requests if r.status == "Pending"
        ),
        "approved": sum(
            1 for r in employee_obj.leave_requests if r.status == "Approved"
        ),
    }
    return render_template(
        "employee/details.html",
        employee=employee_obj,
        attendance_summary=attendance_summary,
        leave_summary=leave_summary
    )


@employee.route("/delete/<int:employee_id>", methods=["POST"])
@login_required
@admin_required
def delete_employee(employee_id):
    employee_obj = Employee.query.get_or_404(employee_id)
    emp_code = employee_obj.employee_code
    success, error = EmployeeService.delete_employee(employee_obj)
    if error:
        flash(f"Failed to delete employee: {error}", "danger")
    else:
        # Audit log
        AuditService.log(
        f"Deleted employee {emp_code}",
            "Employee"
                    )
        db.session.add(log)
        db.session.commit()
        flash("Employee deleted successfully.", "success")
    return redirect(url_for("employee.list_employee"))

