from flask import (
    render_template,
    redirect,
    url_for,
    flash
)

from flask_login import (
    login_user,
    logout_user,
    login_required
)

from app.auth import auth
from app.auth.forms import LoginForm
from app.auth.services import authenticate_user


@auth.route(
    "/login",
    methods=["GET", "POST"]
)
def login():

    form = LoginForm()


    if form.validate_on_submit():

        user = authenticate_user(

            form.username.data,

            form.password.data

        )


        if user:

            login_user(

                user,

                remember=form.remember.data

            )


            flash(

                "Login Successful",

                "success"

            )


            return redirect(

                url_for(

                    "dashboard.index"

                )

            )


        flash(

            "Invalid Username or Password",

            "danger"

        )


    return render_template(

        "auth/login.html",

        form=form

    )


@auth.route("/logout")
@login_required
def logout():

    logout_user()


    flash(

        "Logged Out Successfully",

        "success"

    )


    return redirect(

        url_for(

            "auth.login"

        )

    )