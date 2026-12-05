"""Flask CLI commands for setup, demo data and maintenance."""

import click
from flask.cli import with_appcontext

from app.attendance.services import AttendanceService
from app.employee.utils import validate_password_strength
from app.extensions import db
from app.models import (
    Admin,
    Attendance,
    Department,
    Employee,
    Leave,
)
from app.models.constants import AttendanceStatus, LeaveStatus, LeaveType
from app.utils import utcnow


def register_cli(app):
    app.cli.add_command(init_db)
    app.cli.add_command(seed_demo)
    app.cli.add_command(create_admin)
    app.cli.add_command(mark_absent)


@click.command("init-db")
@with_appcontext
def init_db():
    """Create tables directly (useful for a throwaway SQLite database)."""
    db.create_all()
    click.echo("Database tables created.")


@click.command("create-admin")
@click.option("--username", default="admin", show_default=True)
@click.option("--email", default="admin@facetrackhr.com", show_default=True)
@click.option("--password", default=None, help="Password (prompted when omitted).")
@click.option("--force", is_flag=True, help="Reset the password if the user exists.")
@with_appcontext
def create_admin(username, email, password, force):
    """Create an administrator account."""
    existing = Admin.query.filter(
        (Admin.username == username) | (Admin.email == email)
    ).first()

    if existing and not force:
        click.echo(f"Admin already exists: {existing.username}")
        return

    if password is None:
        password = click.prompt("Password", hide_input=True, confirmation_prompt=True)

    valid, error = validate_password_strength(password)
    if not valid:
        raise click.ClickException(error)

    if existing:
        existing.set_password(password)
        click.echo(f"Password reset for {existing.username}.")
    else:
        admin = Admin(username=username, email=email)
        admin.set_password(password)
        db.session.add(admin)
        click.echo(f"Admin created: {username}")

    db.session.commit()


@click.command("seed-demo")
@with_appcontext
def seed_demo():
    """Create an admin plus realistic demo employees, attendance and leave."""
    if Admin.query.first() and Employee.query.first():
        click.echo("Demo data already present; nothing to do.")
        return

    admin = Admin.query.filter_by(username="admin").first()
    if admin is None:
        admin = Admin(username="admin", email="admin@facetrackhr.com")
        admin.set_password("Demo@123")
        db.session.add(admin)

    department_names = [
        ("ENG", "Engineering", "Product engineering and platform"),
        ("HR", "Human Resources", "People operations"),
        ("SAL", "Sales", "Revenue and partnerships"),
        ("FIN", "Finance", "Accounting and payroll"),
    ]
    departments = {}
    for code, name, description in department_names:
        department = Department.query.filter_by(name=name).first()
        if department is None:
            department = Department(
                department_code=code,
                name=name,
                description=description,
            )
            db.session.add(department)
        departments[name] = department
    db.session.flush()

    employees_data = [
        ("Aarav", "Patel", "aarav.patel@facetrackhr.com", "Engineering", "Software Engineer"),
        ("Diya", "Shah", "diya.shah@facetrackhr.com", "Engineering", "Senior Engineer"),
        ("Rohan", "Mehta", "rohan.mehta@facetrackhr.com", "Sales", "Account Executive"),
        ("Isha", "Desai", "isha.desai@facetrackhr.com", "Human Resources", "HR Specialist"),
        ("Kabir", "Joshi", "kabir.joshi@facetrackhr.com", "Finance", "Payroll Analyst"),
    ]

    employees = []
    for index, (first, last, email, department, designation) in enumerate(
        employees_data, start=1
    ):
        employee = Employee.query.filter_by(email=email).first()
        if employee is None:
            employee = Employee(
                employee_code=f"EMP{index:06d}",
                first_name=first,
                last_name=last,
                email=email,
                department_id=departments[department].id,
                designation=designation,
                employment_type="Full-Time",
                joining_date=utcnow().date(),
            )
            employee.set_password("Employee@123")
            db.session.add(employee)
        employees.append(employee)
    db.session.flush()

    today = utcnow().date()
    if Attendance.query.count() == 0:
        for offset in range(1, 8):
            day = today.fromordinal(today.toordinal() - offset)
            if day.weekday() >= 5:  # skip weekends
                continue
            for employee in employees[:3]:
                check_in = utcnow().replace(
                    year=day.year, month=day.month, day=day.day,
                    hour=9, minute=5, second=0, microsecond=0,
                )
                check_out = check_in.replace(hour=17, minute=30)
                db.session.add(
                    Attendance(
                        employee_id=employee.id,
                        attendance_date=day,
                        check_in=check_in,
                        check_out=check_out,
                        working_hours=8.42,
                        status=AttendanceStatus.PRESENT,
                        attendance_method="Manual",
                    )
                )

    if Leave.query.count() == 0:
        db.session.add(
            Leave(
                employee_id=employees[1].id,
                leave_type=LeaveType.CASUAL,
                start_date=today,
                end_date=today,
                reason="Family appointment.",
                status=LeaveStatus.PENDING,
            )
        )
        db.session.add(
            Leave(
                employee_id=employees[2].id,
                leave_type=LeaveType.SICK,
                start_date=today.fromordinal(today.toordinal() - 3),
                end_date=today.fromordinal(today.toordinal() - 2),
                reason="Fever and rest advised.",
                status=LeaveStatus.APPROVED,
                approved_by=admin.id,
            )
        )

    db.session.commit()
    click.echo("Demo data created.")
    click.echo("Admin login:    admin / Demo@123")
    click.echo("Employee login: EMP000001 / Employee@123")


@click.command("mark-absent")
@with_appcontext
def mark_absent():
    """Mark active employees without a record as absent for today."""
    count = AttendanceService.mark_absent_employees()
    click.echo(f"Marked {count} employee(s) absent.")
