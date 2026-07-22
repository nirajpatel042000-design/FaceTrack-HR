from flask import redirect, url_for


def redirect_to(endpoint, **kwargs):
    """Shortcut for redirect(url_for(...)) to reduce duplication."""
    return redirect(url_for(endpoint, **kwargs))


def go_dashboard():
    """Redirect to the main dashboard."""
    return redirect(url_for("dashboard.index"))


def go_leave_list():
    """Redirect to leave list."""
    return redirect(url_for("leave.list_leave"))


def go_attendance_list():
    """Redirect to attendance list."""
    return redirect(url_for("attendance.list_attendance"))

