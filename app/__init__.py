from flask import Flask, redirect, url_for

from app.extensions import db, migrate, login_manager


def create_app():

    app = Flask(__name__)

    app.config.from_object("config.Config")


    # =========================
    # Initialize Extensions
    # =========================

    db.init_app(app)

    migrate.init_app(app, db)

    login_manager.init_app(app)

    login_manager.login_view = "auth.login"


    # =========================
    # Import Models
    # =========================

    from app.models import (
        Admin,
        Employee,
        Attendance,
        Leave
    )


    # =========================
    # User Loader
    # =========================

    @login_manager.user_loader
    def load_user(user_id):

        admin = Admin.query.get(int(user_id))

        if admin:
            return admin

        return Employee.query.get(int(user_id))


    # =========================
    # Import Blueprints
    # =========================

    from app.auth import auth

    from app.dashboard import dashboard

    from app.employee import employee

    from app.attendance import attendance

    from app.leave import leave


    # =========================
    # Register Blueprints
    # =========================

    app.register_blueprint(
        auth,
        url_prefix="/auth"
    )


    app.register_blueprint(
        dashboard,
        url_prefix="/dashboard"
    )


    app.register_blueprint(
        employee,
        url_prefix="/employee"
    )


    app.register_blueprint(
        attendance,
        url_prefix="/attendance"
    )


    app.register_blueprint(
        leave,
        url_prefix="/leave"
    )


    # =========================
    # Home Route
    # =========================

    @app.route("/")
    def home():

        return redirect(
            url_for(
                "dashboard.index"
            )
        )


    return app