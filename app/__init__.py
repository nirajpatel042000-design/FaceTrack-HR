from flask import (
    Flask,
    redirect,
    url_for,
    render_template,
    current_app
)

from app.extensions import db, migrate, login_manager


def create_app():

    app = Flask(__name__)

    app.config.from_object("config.DevelopmentConfig")


    # =========================
    # Initialize Extensions
    # =========================

    db.init_app(app)

    migrate.init_app(app, db)

    login_manager.init_app(app)

    login_manager.login_view = "auth.login"

    from app.extensions import csrf
    csrf.init_app(app)


    # =========================
    # Import Models
    # =========================

    from app.models import (
        Admin,
        Employee,
        Attendance,
        Leave,
        AuditLog
    )


    # =========================
    # User Loader
    # =========================

    @login_manager.user_loader
    def load_user(user_id):
        try:
            user_type, record_id = user_id.split(":", 1)
            record_id = int(record_id)
        except (AttributeError, TypeError, ValueError):
            # Old sessions used a plain numeric ID. Require a fresh login rather
            # than accidentally authenticating an employee as an admin.
            return None

        if user_type == "admin":
            return db.session.get(Admin, record_id)
        if user_type == "employee":
            return db.session.get(Employee, record_id)
        return None


    # =========================
    # Import Blueprints
    # =========================

    from app.auth import auth

    from app.dashboard import dashboard

    from app.employee import employee

    from app.attendance import attendance

    from app.leave import leave

    from app.face import face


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


    app.register_blueprint(
        face,
        url_prefix="/face"
    )


    # =========================
    # Error Handlers
    # =========================

    @app.errorhandler(404)
    def not_found(e):
        return render_template("errors/404.html"), 404

    @app.errorhandler(403)
    def forbidden(e):
        return render_template("errors/403.html"), 403

    @app.errorhandler(500)
    def server_error(e):
        current_app.logger.error(f"Internal server error: {str(e)}")
        return render_template("errors/500.html"), 500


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
