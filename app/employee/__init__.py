from flask import Blueprint

employee = Blueprint(
    "employee",
    __name__,
    template_folder="../templates/employee"
)

from app.employee import routes