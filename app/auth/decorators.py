from functools import wraps

from flask import flash, redirect, url_for
from flask_login import current_user


def admin_required(view):
    """Restrict a route to administrator accounts.

    ``login_required`` should be applied before this decorator so anonymous
    requests are redirected to the login page instead of failing here.
    """
    @wraps(view)
    def wrapped(*args, **kwargs):
        if getattr(current_user, "role", None) != "admin":
            flash("Administrator access is required.", "danger")
            return redirect(url_for("dashboard.index"))
        return view(*args, **kwargs)
    return wrapped
