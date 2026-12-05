"""FaceTrack-HR application factory."""

import os

from flask import Flask, redirect, render_template, url_for

from app.extensions import csrf, db, login_manager, migrate
from config import ActiveConfig, config_map, validate_config


def create_app(config_name=None):
    """Create and configure the Flask application.

    ``config_name`` may be a name (``"testing"``), a configuration class, or
    ``None`` to use ``FLASK_ENV``/``APP_ENV`` (development by default).
    """

    if config_name is None:
        config_class = ActiveConfig
    elif isinstance(config_name, str):
        config_class = config_map.get(config_name.lower(), ActiveConfig)
    else:
        config_class = config_name

    validate_config(config_class)

    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_class)

    # Runtime directories -------------------------------------------------
    os.makedirs(app.instance_path, exist_ok=True)
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
    os.makedirs(os.path.join(app.instance_path, "dataset"), exist_ok=True)
    os.makedirs(os.path.join(app.instance_path, "trainer"), exist_ok=True)

    # Extensions ----------------------------------------------------------
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    login_manager.login_view = "auth.login"
    login_manager.login_message = "Please log in to continue."
    login_manager.login_message_category = "warning"
    csrf.init_app(app)

    # Models must be imported before migrations/CLI commands run.
    from app.models import Admin, Attendance, AuditLog, Employee, Leave  # noqa: F401

    @login_manager.user_loader
    def load_user(user_id):
        try:
            user_type, record_id = user_id.split(":", 1)
            record_id = int(record_id)
        except (AttributeError, TypeError, ValueError):
            # Old sessions used a plain numeric ID. Require a fresh login
            # rather than accidentally authenticating an employee as an admin.
            return None

        if user_type == "admin":
            return db.session.get(Admin, record_id)
        if user_type == "employee":
            return db.session.get(Employee, record_id)
        return None

    # Blueprints ----------------------------------------------------------
    from app.attendance import attendance
    from app.auth import auth
    from app.dashboard import dashboard
    from app.employee import employee
    from app.face import face
    from app.leave import leave

    app.register_blueprint(auth, url_prefix="/auth")
    app.register_blueprint(dashboard, url_prefix="/dashboard")
    app.register_blueprint(employee, url_prefix="/employee")
    app.register_blueprint(attendance, url_prefix="/attendance")
    app.register_blueprint(leave, url_prefix="/leave")
    app.register_blueprint(face, url_prefix="/face")

    # Error handlers ------------------------------------------------------
    @app.errorhandler(403)
    def forbidden(error):
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def not_found(error):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def server_error(error):
        db.session.rollback()
        app.logger.exception("Internal server error")
        return render_template("errors/500.html"), 500

    # Entry point ---------------------------------------------------------
    @app.route("/")
    def home():
        return redirect(url_for("dashboard.index"))

    # CLI ----------------------------------------------------------------
    from app.cli import register_cli

    register_cli(app)

    @app.shell_context_processor
    def shell_context():
        return {
            "db": db,
            "Admin": Admin,
            "Employee": Employee,
            "Attendance": Attendance,
            "Leave": Leave,
            "AuditLog": AuditLog,
        }

    return app
