"""Set an employee password from the command line.

Usage:
    python set_employee_password.py EMP000001
    python set_employee_password.py --email person@example.com

The new password is prompted twice and validated against the application
password policy.  The value is never written to the console.
"""

import argparse
import getpass
import sys

from app import create_app
from app.employee.utils import validate_password_strength
from app.extensions import db
from app.models import Employee


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("employee_code", nargs="?", help="Employee code, e.g. EMP000001")
    parser.add_argument("--email", help="Look the employee up by email instead")
    return parser.parse_args()


def main():
    args = parse_args()
    if not args.employee_code and not args.email:
        print("Provide an employee code or --email.", file=sys.stderr)
        raise SystemExit(1)

    password = getpass.getpass("New password: ")
    confirm = getpass.getpass("Confirm password: ")
    if password != confirm:
        print("Passwords do not match.", file=sys.stderr)
        raise SystemExit(1)

    valid, error = validate_password_strength(password)
    if not valid:
        print(error, file=sys.stderr)
        raise SystemExit(1)

    app = create_app()
    with app.app_context():
        query = Employee.query
        if args.email:
            query = query.filter_by(email=args.email)
        else:
            query = query.filter_by(employee_code=args.employee_code)

        employee = query.first()
        if employee is None:
            print("Employee not found.", file=sys.stderr)
            raise SystemExit(1)

        employee.set_password(password)
        db.session.commit()
        print(f"Password updated for {employee.employee_code} ({employee.email}).")


if __name__ == "__main__":
    main()
