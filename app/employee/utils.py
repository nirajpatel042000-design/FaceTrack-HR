import os
import re

from werkzeug.utils import secure_filename

from app.models import Employee

ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png"}

MAX_FILE_SIZE = 5 * 1024 * 1024  # 5 MB

PASSWORD_MIN_LENGTH = 8

PASSWORD_REGEX = re.compile(
    r"^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[!@#$%^&*(),.?\":{}|<>_\-]).+$"
)


def generate_employee_code():
    """Generate the next sequential employee code without a COUNT race."""
    last = Employee.query.order_by(Employee.id.desc()).first()
    next_number = (last.id if last else 0) + 1

    while True:
        code = f"EMP{next_number:06d}"
        if Employee.query.filter_by(employee_code=code).first() is None:
            return code
        next_number += 1


def validate_password_strength(password):
    """Validate a password against the application security policy."""
    if not password or len(password) < PASSWORD_MIN_LENGTH:
        return False, (
            f"Password must be at least {PASSWORD_MIN_LENGTH} characters long."
        )

    if not re.search(r"[A-Z]", password):
        return False, "Password must contain at least one uppercase letter."

    if not re.search(r"[a-z]", password):
        return False, "Password must contain at least one lowercase letter."

    if not re.search(r"\d", password):
        return False, "Password must contain at least one digit."

    if not re.search(r"[!@#$%^&*(),.?\":{}|<>_\-]", password):
        return False, "Password must contain at least one special character."

    return True, None


def allowed_file(filename):
    """Return ``True`` when the upload has an allowed extension."""
    if not filename or "." not in filename:
        return False
    ext = filename.rsplit(".", 1)[1].lower()
    return ext in ALLOWED_EXTENSIONS


def validate_upload(file_storage):
    """Validate an uploaded image for type and size."""
    if file_storage is None or file_storage.filename == "":
        return False, "No file selected.", None

    if not allowed_file(file_storage.filename):
        return (
            False,
            f"File type not allowed. Allowed types: {', '.join(sorted(ALLOWED_EXTENSIONS))}",
            None,
        )

    file_storage.seek(0, os.SEEK_END)
    file_size = file_storage.tell()
    file_storage.seek(0)

    if file_size > MAX_FILE_SIZE:
        max_mb = MAX_FILE_SIZE / (1024 * 1024)
        return False, f"File too large. Maximum size: {max_mb:.0f} MB.", None

    filename = secure_filename(file_storage.filename)
    return True, None, filename
