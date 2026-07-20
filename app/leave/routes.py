from flask import (
    render_template,
    redirect,
    url_for,
    flash,
    request
)

from flask_login import (
    login_required,
    current_user
)

from datetime import datetime

from app.leave import leave

from app.leave.services import LeaveBalanceService

from app.extensions import db

from app.models import Leave


@leave.route("/")
@login_required
def list_leave():

    is_admin = (

        hasattr(current_user, "role")

        and current_user.role == "admin"

    )


    if is_admin:

        leaves = Leave.query.order_by(

            Leave.start_date.desc()

        ).all()

    else:

        leaves = Leave.query.filter_by(

            employee_id=current_user.id

        ).order_by(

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


        requested_days = (

            end_date -

            start_date

        ).days + 1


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


    balance = LeaveBalanceService.get_balance(

        current_user.id

    )


    return render_template(

        "leave/create.html",

        balance=balance

    )


@leave.route(

    "/<int:leave_id>/approve",

    methods=["POST"]

)
@login_required
def approve_leave(leave_id):

    if not (

    hasattr(current_user, "role")

    and current_user.role == "admin"

):

        flash(

            "Only administrators can approve leave requests.",

            "danger"

        )

        return redirect(

            url_for(
                "leave.list_leave"
            )

        )


    leave_request = Leave.query.get_or_404(

        leave_id

    )


    if leave_request.status != "Pending":

        flash(

            "Only pending leave requests can be approved.",

            "danger"

        )

        return redirect(

            url_for(
                "leave.list_leave"
            )

        )


    leave_request.status = "Approved"

    leave_request.approved_by = current_user.id

    leave_request.updated_at = datetime.utcnow()


    db.session.commit()


    flash(

        "Leave request approved successfully.",

        "success"

    )


    return redirect(

        url_for(
            "leave.list_leave"
        )

    )


@leave.route(

    "/<int:leave_id>/reject",

    methods=["POST"]

)
@login_required
def reject_leave(leave_id):

    if not (

    hasattr(current_user, "role")

    and current_user.role == "admin"

):

        flash(

            "Only administrators can reject leave requests.",

            "danger"

        )

        return redirect(

            url_for(
                "leave.list_leave"
            )

        )


    leave_request = Leave.query.get_or_404(

        leave_id

    )


    if leave_request.status != "Pending":

        flash(

            "Only pending leave requests can be rejected.",

            "danger"

        )

        return redirect(

            url_for(
                "leave.list_leave"
            )

        )


    leave_request.status = "Rejected"

    leave_request.approved_by = current_user.id

    leave_request.updated_at = datetime.utcnow()


    db.session.commit()


    flash(

        "Leave request rejected.",

        "danger"

    )


    return redirect(

        url_for(
            "leave.list_leave"
        )

    )


@leave.route(

    "/<int:leave_id>/cancel",

    methods=["POST"]

)
@login_required
def cancel_leave(leave_id):

    leave_request = Leave.query.get_or_404(

        leave_id

    )


    if not (

    hasattr(current_user, "role")

    and current_user.role == "admin"

):

        if leave_request.employee_id != current_user.id:

            flash(

                "You are not allowed to cancel this leave request.",

                "danger"

            )

            return redirect(

                url_for(
                    "leave.list_leave"
                )

            )


    if leave_request.status != "Pending":

        flash(

            "Only pending leave requests can be cancelled.",

            "danger"

        )

        return redirect(

            url_for(
                "leave.list_leave"
            )

        )


    leave_request.status = "Cancelled"

    leave_request.updated_at = datetime.utcnow()


    db.session.commit()


    flash(

        "Leave request cancelled successfully.",

        "success"

    )


    return redirect(

        url_for(
            "leave.list_leave"
        )

    )


@leave.route(

    "/<int:leave_id>"

)
@login_required
def leave_details(leave_id):

    leave_request = Leave.query.get_or_404(

        leave_id

    )


    if current_user.role != "admin":

        if leave_request.employee_id != current_user.id:

            flash(

                "You are not allowed to view this leave request.",

                "danger"

            )

            return redirect(

                url_for(
                    "leave.list_leave"
                )

            )


    return render_template(

        "leave/details.html",

        leave=leave_request

    )