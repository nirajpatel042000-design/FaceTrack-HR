from flask import render_template, redirect, url_for, flash
from flask_login import login_required

from app.employee import employee
from app.employee.forms import EmployeeForm
from app.employee.services import EmployeeService
from app.models import Employee


@employee.route("/")
@login_required
def list_employee():
    employees = Employee.query.order_by(Employee.id.desc()).all()
    return render_template("employee/list.html", employees=employees)


@employee.route("/add", methods=["GET", "POST"])
@login_required
def add_employee():
    form = EmployeeForm()

    if form.validate_on_submit():
        EmployeeService.create_employee(form)

        flash("Employee Added Successfully", "success")
        return redirect(url_for("employee.list_employee"))

    return render_template("employee/add.html", form=form)


@employee.route("/edit/<int:employee_id>", methods=["GET", "POST"])
@login_required
def edit_employee(employee_id):
    employee_obj = Employee.query.get_or_404(employee_id)
    form = EmployeeForm(obj=employee_obj)

    if form.validate_on_submit():
        EmployeeService.update_employee(employee_obj, form)

        flash("Employee Updated Successfully", "success")
        return redirect(url_for("employee.list_employee"))

    return render_template(
        "employee/edit.html",
        form=form,
        employee=employee_obj,
    )
    
@employee.route(
    "/delete/<int:employee_id>",
    methods=["POST"]
)
@login_required
def delete_employee(employee_id):

    employee_obj = Employee.query.get_or_404(
        employee_id
    )

    EmployeeService.delete_employee(
        employee_obj
    )

    flash(
        "Employee Deleted Successfully",
        "success"
    )

    return redirect(
        url_for("employee.list_employee")
    )

