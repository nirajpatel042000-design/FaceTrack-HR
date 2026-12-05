from datetime import datetime

from flask import flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app.auth.decorators import admin_required
from app.extensions import db
from app.leave import leave
from app.leave.services import LeaveBalanceService
from app.models import Leave
from app.models.constants import LeaveStatus, LeaveType
from app.services.audit_service import AuditService
from app.utils import utcnow


@leave.route("/")
@login_required
def list_leave():
    page = max(request.args.get("page", 1, type=int), 1)
    per_page = min(max(request.args.get("per_page", 20, type=int), 1), 100)

    if current_user.role == "admin":
        pagination = Leave.query.order_by(
            Leave.start_date.desc()
        ).paginate(page=page, per_page=per_page, error_out=False)
    else:
        pagination = Leave.query.filter_by(
            employee_id=current_user.id
        ).order_by(
            Leave.start_date.desc()
        ).paginate(page=page, per_page=per_page, error_out=False)

    return render_template(
        "leave/list.html",
        leaves=pagination.items,
        pagination=pagination,
    )


@leave.route("/create", methods=["GET", "POST"])
@login_required
def create_leave():
    if current_user.role == "admin":
        flash("Administrators cannot submit leave requests.", "warning")
        return redirect(url_for("leave.list_leave"))

    if request.method == "POST":
        leave_type = request.form.get("leave_type", "").strip()
        start_date_text = request.form.get("start_date", "").strip()
        end_date_text = request.form.get("end_date", "").strip()
        reason = request.form.get("reason", "").strip()

        valid_types = {value for value, _ in LeaveType.CHOICES}
        if leave_type not in valid_types:
            flash("Please select a valid leave type.", "danger")
            return redirect(url_for("leave.create_leave"))

        if not start_date_text or not end_date_text:
            flash("Please select both start and end dates.", "danger")
            return redirect(url_for("leave.create_leave"))

        try:
            start_date = datetime.strptime(start_date_text, "%Y-%m-%d").date()
            end_date = datetime.strptime(end_date_text, "%Y-%m-%d").date()
        except (ValueError, TypeError):
            flash("Invalid date format. Use YYYY-MM-DD.", "danger")
            return redirect(url_for("leave.create_leave"))

        if end_date < start_date:
            flash("End date cannot be before start date.", "danger")
            return redirect(url_for("leave.create_leave"))

        requested_days = (end_date - start_date).days + 1
        if requested_days > 30:
            flash("A single leave request cannot exceed 30 days.", "danger")
            return redirect(url_for("leave.create_leave"))

        overlapping_leave = Leave.query.filter(
            Leave.employee_id == current_user.id,
            Leave.status.in_([LeaveStatus.PENDING, LeaveStatus.APPROVED]),
            Leave.start_date <= end_date,
            Leave.end_date >= start_date,
        ).first()

        if overlapping_leave is not None:
            flash(
                "You already have a leave request for these dates.",
                "danger",
            )
            return redirect(url_for("leave.create_leave"))

        balance = LeaveBalanceService.get_balance(current_user.id)
        if leave_type in balance:
            remaining_days = balance[leave_type]["remaining"]
            if requested_days > remaining_days:
                flash(
                    f"Insufficient {leave_type} balance. "
                    f"Remaining: {remaining_days} day(s).",
                    "danger",
                )
                return redirect(url_for("leave.create_leave"))

        new_leave = Leave(
            employee_id=current_user.id,
            leave_type=leave_type,
            start_date=start_date,
            end_date=end_date,
            reason=reason or None,
            status=LeaveStatus.PENDING,
        )
        db.session.add(new_leave)
        db.session.commit()

        flash("Leave request submitted successfully.", "success")
        return redirect(url_for("leave.list_leave"))

    balance = LeaveBalanceService.get_balance(current_user.id)
    return render_template("leave/create.html", balance=balance)


@leave.route("/<int:leave_id>/approve", methods=["POST"])
@login_required
@admin_required
def approve_leave(leave_id):
    leave_request = db.get_or_404(Leave, leave_id)

    if leave_request.status != LeaveStatus.PENDING:
        flash("Only pending leave can be approved.", "warning")
        return redirect(url_for("leave.list_leave"))

    leave_request.status = LeaveStatus.APPROVED
    leave_request.approved_by = current_user.id
    leave_request.updated_at = utcnow()
    db.session.commit()

    AuditService.log(
        f"Approved leave #{leave_id} for employee #{leave_request.employee_id}",
        "Leave",
    )
    flash("Leave approved successfully.", "success")
    return redirect(url_for("leave.leave_details", leave_id=leave_id))


@leave.route("/<int:leave_id>/reject", methods=["POST"])
@login_required
@admin_required
def reject_leave(leave_id):
    leave_request = db.get_or_404(Leave, leave_id)

    if leave_request.status != LeaveStatus.PENDING:
        flash("Only pending leave can be rejected.", "warning")
        return redirect(url_for("leave.list_leave"))

    leave_request.status = LeaveStatus.REJECTED
    leave_request.approved_by = current_user.id
    leave_request.updated_at = utcnow()
    db.session.commit()

    AuditService.log(
        f"Rejected leave #{leave_id} for employee #{leave_request.employee_id}",
        "Leave",
    )
    flash("Leave rejected successfully.", "success")
    return redirect(url_for("leave.leave_details", leave_id=leave_id))


@leave.route("/<int:leave_id>/cancel", methods=["POST"])
@login_required
def cancel_leave(leave_id):
    leave_request = db.get_or_404(Leave, leave_id)

    if leave_request.employee_id != current_user.id:
        flash("You are not authorized to cancel this leave.", "danger")
        return redirect(url_for("leave.list_leave"))

    if leave_request.status != LeaveStatus.PENDING:
        flash("Only pending leave can be cancelled.", "warning")
        return redirect(url_for("leave.list_leave"))

    leave_request.status = LeaveStatus.CANCELLED
    leave_request.updated_at = utcnow()
    db.session.commit()

    flash("Leave cancelled successfully.", "success")
    return redirect(url_for("leave.list_leave"))


@leave.route("/<int:leave_id>")
@login_required
def leave_details(leave_id):
    leave_request = db.get_or_404(Leave, leave_id)

    if (
        current_user.role != "admin"
        and leave_request.employee_id != current_user.id
    ):
        flash("You are not authorized to view this leave request.", "danger")
        return redirect(url_for("leave.list_leave"))

    balance = LeaveBalanceService.get_balance(leave_request.employee_id)
    return render_template(
        "leave/details.html",
        leave=leave_request,
        balance=balance,
    )
