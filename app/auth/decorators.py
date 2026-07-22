from functools import wraps

from flask import flash, redirect, url_for
from flask_login import current_user


def admin_required(view):
    """Restrict access to administrator accounts only.

    Use as a decorator on any route that should only be accessible
    by users with role == 'admin'.
    """
    @wraps(view)
    def wrapped(*args, **kwargs):
        if current_user.role != "admin":
            flash("Administrator access is required.", "danger")
            return redirect(url_for("dashboard.index"))
        return view(*args, **kwargs)
    return wrapped
