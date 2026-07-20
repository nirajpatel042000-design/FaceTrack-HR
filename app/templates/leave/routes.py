from flask import (
    render_template,
    redirect,
    url_for,
    flash,
    request
)

from app.leave.services import LeaveBalanceService

from flask_login import current_user, login_required

from datetime import datetime

from app.leave import leave

from app.extensions import db

from app.models import Leave

from sqlalchemy import and_


@leave.route("/")
@login_required
def list_leave():

    leaves = Leave.query.order_by(
        Leave.start_date.desc()
    ).all()

    return render_template(
        "leave/list.html",
        leaves=leaves
    )


@leave.route(
    "/create",
    methods=["GET", "POST"]
)
@login_required
def create_leave():

    if request.method == "POST":

        leave_type = request.form.get(
            "leave_type"
        )

        start_date_text = request.form.get(
            "start_date"
        )

        end_date_text = request.form.get(
            "end_date"
        )

        reason = request.form.get(
            "reason"
        )


        if not leave_type:

            flash(
                "Please select a leave type.",
                "danger"
            )

            return redirect(
                url_for(
                    "leave.create_leave"
                )
            )


        if not start_date_text or not end_date_text:

            flash(
                "Please select both start and end dates.",
                "danger"
            )

            return redirect(
                url_for(
                    "leave.create_leave"
                )
            )


        start_date = datetime.strptime(
            start_date_text,
            "%Y-%m-%d"
        ).date()


        end_date = datetime.strptime(
            end_date_text,
            "%Y-%m-%d"
        ).date()


        if end_date < start_date:

            flash(
                "End date cannot be before start date.",
                "danger"
            )

            return redirect(
                url_for(
                    "leave.create_leave"
                )
            )


        # Check overlapping leave

        overlapping_leave = Leave.query.filter(

            Leave.employee_id == current_user.id,

            Leave.status.in_(
                ["Pending", "Approved"]
            ),

            Leave.start_date <= end_date,

            Leave.end_date >= start_date

        ).first()


        if overlapping_leave:

            flash(
                "You already have a leave request for these dates.",
                "danger"
            )

            return redirect(
                url_for(
                    "leave.create_leave"
                )
            )


        # Calculate requested days

        requested_days = (

            end_date -

            start_date

        ).days + 1


        # Check leave balance

        balance = LeaveBalanceService.get_balance(

            current_user.id

        )


        if leave_type in balance:

            remaining_days = balance[leave_type]["remaining"]


            if requested_days > remaining_days:

                flash(

                    f"Insufficient {leave_type} balance. "
                    f"Remaining: {remaining_days} day(s).",

                    "danger"

                )

                return redirect(

                    url_for(
                        "leave.create_leave"
                    )

                )


        # Create leave request

        new_leave = Leave(

            employee_id=current_user.id,

            leave_type=leave_type,

            start_date=start_date,

            end_date=end_date,

            reason=reason,

            status="Pending"

        )


        db.session.add(

            new_leave

        )

        db.session.commit()


        flash(

            "Leave request submitted successfully.",

            "success"

        )


        return redirect(

            url_for(
                "leave.list_leave"
            )

        )


    # Get leave balance

    balance = LeaveBalanceService.get_balance(

        current_user.id

    )


    return render_template(

        "leave/create.html",

        balance=balance

    )