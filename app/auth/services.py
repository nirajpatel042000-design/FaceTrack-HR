from app.models import Admin


def authenticate_admin(username, password):

    admin = Admin.query.filter_by(
        username=username
    ).first()

    if admin and admin.check_password(password):
        return admin

    return None