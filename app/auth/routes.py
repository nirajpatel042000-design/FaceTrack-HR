from urllib.parse import urljoin, urlparse

from flask import flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user

from app.auth import auth
from app.auth.forms import LoginForm
from app.auth.services import authenticate_user


def _safe_next(target):
    """Only allow redirects back to this application."""
    if not target:
        return None
    host_url = urlparse(request.host_url)
    redirect_url = urlparse(urljoin(request.host_url, target))
    if redirect_url.scheme in {"http", "https"} and host_url.netloc == redirect_url.netloc:
        return redirect_url.path + (
            f"?{redirect_url.query}" if redirect_url.query else ""
        )
    return None


@auth.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))

    form = LoginForm()

    if form.validate_on_submit():
        user = authenticate_user(form.username.data, form.password.data)

        if user is not None:
            login_user(user, remember=form.remember.data)
            flash("Login successful.", "success")
            return redirect(
                _safe_next(request.args.get("next"))
                or url_for("dashboard.index")
            )

        flash("Invalid username or password.", "danger")

    return render_template("auth/login.html", form=form)


@auth.route("/logout")
@login_required
def logout():
    logout_user()
    flash("Logged out successfully.", "success")
    return redirect(url_for("auth.login"))
