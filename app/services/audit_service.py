from flask import request
from flask_login import current_user

from app.extensions import db
from app.models import AuditLog


class AuditService:

    @staticmethod
    def log(action, module):

        if not current_user.is_authenticated:
            return

        if getattr(current_user, "role", None) != "admin":
            return

        log = AuditLog(
            admin_id=current_user.id,
            action=action,
            module=module,
            ip_address=request.remote_addr
        )

        db.session.add(log)
        db.session.commit()