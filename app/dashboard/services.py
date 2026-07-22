import os
from datetime import date, timedelta

from app.models import (
    Employee,
    Department,
    Attendance,
    Leave
)


class DashboardService:

    @staticmethod
    def get_face_profiles_count():
        """Get total number of employees with face profiles."""
        from app.face.services import DATASET_DIR
        dataset_path = DATASET_DIR
        if not os.path.exists(dataset_path):
            return 0
        employee_ids = set()
        for f in os.listdir(dataset_path):
            if f.endswith(".jpg") and "_" in f:
                try:
                    emp_id = int(f.split("_")[0])
                    employee_ids.add(emp_id)
                except (ValueError, IndexError):
                    continue
        return len(employee_ids)

    @staticmethod
    def statistics(current_user):

        today = date.today()

        is_admin = (

            hasattr(current_user, "role")

            and current_user.role == "admin"

        )

        face_profiles = DashboardService.get_face_profiles_count()


        if is_admin:

            today_query = Attendance.query.filter(

                Attendance.attendance_date == today

            )

            chart_data = []
            for offset in range(29, -1, -1):
                report_date = today - timedelta(days=offset)
                chart_data.append({
                    "date": report_date.strftime("%d %b"),
                    "count": Attendance.query.filter(
                        Attendance.attendance_date == report_date,
                        Attendance.status.in_(["Present", "Late"])
                    ).count()
                })

            return {

                "total_employees":
                    Employee.query.count(),

                "today_attendance":
                    today_query.count(),

                "present_today":
                    today_query.filter(

                        Attendance.status == "Present"

                    ).count(),

                "late_today": today_query.filter(Attendance.status == "Late").count(),

                "absent_today": today_query.filter(Attendance.status == "Absent").count(),

                "currently_working":
                    today_query.filter(

                        Attendance.check_in.isnot(None),

                        Attendance.check_out.is_(None)

                    ).count(),

                "checked_out_today":
                    today_query.filter(

                        Attendance.check_out.isnot(None)

                    ).count(),

                "total_departments":
                    Department.query.count(),

                "pending_leave":
                    Leave.query.filter(

                        Leave.status == "Pending"

                    ).count(),

                "face_profiles":
                    face_profiles,

                "current_attendance":
                    None,

                "attendance_chart": chart_data

            }


        current_attendance = Attendance.query.filter_by(

            employee_id=current_user.id,

            attendance_date=today

        ).first()


        employee_leave_count = Leave.query.filter(

            Leave.employee_id == current_user.id,
            Leave.status == "Pending"

        ).count()


        return {

            "total_employees":
                None,

            "today_attendance":

                1 if current_attendance else 0,

            "present_today":

                1 if current_attendance else 0,

            "currently_working":

                1 if (

                    current_attendance

                    and current_attendance.check_in

                    and not current_attendance.check_out

                )

                else 0,

            "checked_out_today":

                1 if (

                    current_attendance

                    and current_attendance.check_out

                )

                else 0,

            "total_departments":
                None,

            "pending_leave":
                employee_leave_count,

            "face_profiles":
                face_profiles,

            "current_attendance":
                current_attendance,

            "late_today": 1 if current_attendance and current_attendance.status == "Late" else 0,

            "absent_today": 1 if current_attendance and current_attendance.status == "Absent" else 0,

            "attendance_chart": []

        }

