from app.models import Leave


class LeaveBalanceService:

    LEAVE_LIMITS = {

        "Casual Leave": 12,

        "Sick Leave": 10,

        "Annual Leave": 15

    }


    @staticmethod
    def get_balance(employee_id):

        balance = {}


        for leave_type, total_days in (

            LeaveBalanceService.LEAVE_LIMITS.items()

        ):

            used_days = 0


            leaves = Leave.query.filter(

                Leave.employee_id == employee_id,

                Leave.leave_type == leave_type,

                Leave.status.in_(

                    ["Approved", "Pending"]

                )

            ).all()


            for leave in leaves:

                used_days += (

                    leave.end_date -

                    leave.start_date

                ).days + 1


            balance[leave_type] = {

                "total": total_days,

                "used": used_days,

                "remaining": max(

                    total_days - used_days,

                    0

                )

            }


        return balance