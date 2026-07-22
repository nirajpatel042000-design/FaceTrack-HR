from flask import Blueprint

face = Blueprint(
    "face",
    __name__,
    url_prefix="/face"
)

from app.face import routes

