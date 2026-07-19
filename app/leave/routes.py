from flask import (
    render_template,
    redirect,
    url_for,
    flash,
    request
)

from flask_login import login_required, current_user

from datetime import datetime

from app.leave import leave

from app.extensions import db

from app.models import Leave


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

        start_date = datetime.strptime(
            request.form.get("start_date"),
            "%Y-%m-%d"
        ).date()

        end_date = datetime.strptime(
            request.form.get("end_date"),
            "%Y-%m-%d"
        ).date()

        reason = request.form.get(
            "reason"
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

    return render_template(
        "leave/create.html"
    )


@leave.route(
    "/<int:leave_id>/approve",
    methods=["POST"]
)
@login_required
def approve_leave(leave_id):

    leave_request = Leave.query.get_or_404(
        leave_id
    )

    leave_request.status = "Approved"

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

    leave_request = Leave.query.get_or_404(
        leave_id
    )

    leave_request.status = "Rejected"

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