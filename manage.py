import sys

from app import create_app
from app.extensions import db, migrate
from app.attendance.services import AttendanceService

app = create_app()

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "mark-absent":
        with app.app_context():
            count = AttendanceService.mark_absent_employees()
            print(f"Marked {count} employee(s) absent.")
    else:
        app.run(debug=True)
