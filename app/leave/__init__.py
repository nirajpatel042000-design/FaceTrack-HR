from flask import Blueprint


leave = Blueprint(
    "leave",
    __name__,
    url_prefix="/leave"
)


from app.leave import routes