from flask import Blueprint

dashboard = Blueprint(
    "dashboard",
    __name__,
    template_folder="../templates/dashboard"
)

from app.dashboard import routes