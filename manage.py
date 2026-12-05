"""Project entry point for development and small maintenance tasks.

Prefer the Flask CLI for database and maintenance commands:

    flask db upgrade
    flask seed-demo
    flask create-admin
    flask mark-absent

Run the development server with:

    python manage.py
"""

import os
import sys

from app import create_app
from app.attendance.services import AttendanceService

app = create_app()


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "mark-absent":
        with app.app_context():
            count = AttendanceService.mark_absent_employees()
            print(f"Marked {count} employee(s) absent.")
        return

    app.run(
        host=os.getenv("FLASK_HOST", "0.0.0.0"),
        port=int(os.getenv("FLASK_PORT", "5000")),
        debug=True,
    )


if __name__ == "__main__":
    main()
