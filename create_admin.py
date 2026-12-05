"""Create or reset an administrator account.

This is a convenience wrapper around ``flask create-admin``.  Prefer the Flask
CLI for normal use:

    flask create-admin --username admin --email admin@example.com

This script can also read credentials from the environment, which is handy for
container/bootstrap scripts:

    ADMIN_USERNAME=admin ADMIN_PASSWORD=... python create_admin.py
"""

import getpass
import os
import sys

from app import create_app
from app.employee.utils import validate_password_strength
from app.extensions import db
from app.models import Admin


def _read_password():
    password = os.getenv("ADMIN_PASSWORD")
    if password:
        return password

    password = getpass.getpass("Password: ")
    confirm = getpass.getpass("Confirm password: ")
    if password != confirm:
        print("Passwords do not match.", file=sys.stderr)
        raise SystemExit(1)
    return password


def main():
    username = os.getenv("ADMIN_USERNAME", "admin")
    email = os.getenv("ADMIN_EMAIL", "admin@facetrackhr.com")
    password = _read_password()

    valid, error = validate_password_strength(password)
    if not valid:
        print(error, file=sys.stderr)
        raise SystemExit(1)

    app = create_app()
    with app.app_context():
        admin = Admin.query.filter(
            (Admin.username == username) | (Admin.email == email)
        ).first()

        if admin is None:
            admin = Admin(username=username, email=email)
            db.session.add(admin)
            action = "created"
        else:
            action = "updated"

        admin.set_password(password)
        db.session.commit()

    print(f"Admin {action}: {username} <{email}>")


if __name__ == "__main__":
    main()
