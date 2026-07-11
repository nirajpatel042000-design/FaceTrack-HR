from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_migrate import Migrate

db = SQLAlchemy()
migrate = Migrate()
login_manager = LoginManager()


def create_app():
    app = Flask(__name__)
    app.config.from_object("config.Config")

    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)

    login_manager.login_view = "auth.login"

    # Import all models
    from app.models import Admin, Employee, Attendance, Department, Leave

    @app.route("/")
    def home():
        return "<h1>FaceTrack HR is Running 🚀</h1>"

    return app