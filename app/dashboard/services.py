from datetime import date

from app.models import (
    Employee,
    Department,
    Attendance,
    Leave
)


class DashboardService:

    @staticmethod
    def statistics(current_user):

        today = date.today()

        is_admin = (

            hasattr(current_user, "role")

            and current_user.role == "admin"

        )


        if is_admin:

            today_query = Attendance.query.filter(

                Attendance.attendance_date == today

            )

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
                    Leave.query.filter(

                        Leave.status == "Pending"

                    ).count(),

                "current_attendance":
                    None

            }


        current_attendance = Attendance.query.filter_by(

            employee_id=current_user.id,

            attendance_date=today

        ).first()


        employee_leave_count = Leave.query.filter(

            Leave.employee_id == current_user.id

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

            "current_attendance":
                current_attendance

        }