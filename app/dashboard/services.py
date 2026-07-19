from datetime import date, timedelta

from app.models import (
    Employee,
    Department,
    Attendance,
    Leave
)


class DashboardService:

    @staticmethod
    def statistics():

        today = date.today()

        today_query = Attendance.query.filter(
            Attendance.attendance_date == today
        )

        attendance_chart = []

        for i in range(6, -1, -1):

            current_date = today - timedelta(days=i)

            attendance_count = Attendance.query.filter(
                Attendance.attendance_date == current_date
            ).count()

            attendance_chart.append({

                "date": current_date.strftime("%d-%m"),

                "count": attendance_count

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
                Leave.query.count(),

            "attendance_chart":
                attendance_chart

        }