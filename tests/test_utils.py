"""Shared utility tests."""

import io
from datetime import datetime, timedelta, timezone

from werkzeug.datastructures import FileStorage

from app.attendance.services import AttendanceService
from app.employee.utils import (
    allowed_file,
    generate_employee_code,
    validate_password_strength,
    validate_upload,
)
from app.utils import as_naive_utc, utcnow


def test_utcnow_is_naive_utc():
    now = utcnow()
    assert now.tzinfo is None
    assert abs(now - datetime.now(timezone.utc).replace(tzinfo=None)) < timedelta(
        seconds=5
    )


def test_as_naive_utc_normalises_aware_datetimes():
    aware = datetime(2025, 1, 1, 12, 0, tzinfo=timezone.utc)
    assert as_naive_utc(aware) == datetime(2025, 1, 1, 12, 0)
    assert as_naive_utc(None) is None


def test_password_policy_accepts_strong_password():
    valid, error = validate_password_strength("Strong@123")
    assert valid is True
    assert error is None


def test_password_policy_rejects_short_password():
    valid, error = validate_password_strength("Ab@1")
    assert valid is False
    assert "8 characters" in error


def test_password_policy_requires_each_character_class():
    for password, expected in [
        ("lowercase@123", "uppercase"),
        ("UPPERCASE@123", "lowercase"),
        ("NoDigits@abc", "digit"),
        ("NoSpecial123", "special"),
    ]:
        valid, error = validate_password_strength(password)
        assert valid is False
        assert expected in error


def test_allowed_file_extensions():
    assert allowed_file("photo.jpg") is True
    assert allowed_file("photo.PNG") is True
    assert allowed_file("photo.jpeg") is True
    assert allowed_file("photo.gif") is False
    assert allowed_file("no-extension") is False
    assert allowed_file("") is False


def test_validate_upload_accepts_small_png():
    upload = FileStorage(
        stream=io.BytesIO(b"\x89PNG\r\n\x1a\nfake"),
        filename="photo.png",
    )
    valid, error, filename = validate_upload(upload)

    assert valid is True
    assert error is None
    assert filename == "photo.png"


def test_validate_upload_rejects_disallowed_type():
    upload = FileStorage(stream=io.BytesIO(b"data"), filename="notes.txt")
    valid, error, _ = validate_upload(upload)

    assert valid is False
    assert "File type not allowed" in error


def test_validate_upload_rejects_missing_file():
    valid, error, filename = validate_upload(None)

    assert valid is False
    assert "No file selected" in error
    assert filename is None


def test_generate_employee_code_is_sequential(app, employee):
    assert generate_employee_code() == "EMP000002"


def test_validate_date_accepts_and_rejects(app):
    parsed, error = AttendanceService.validate_date("2025-03-04")
    assert parsed.isoformat() == "2025-03-04"
    assert error is None

    parsed, error = AttendanceService.validate_date("04/03/2025")
    assert parsed is None
    assert "Invalid" in error

    parsed, error = AttendanceService.validate_date("")
    assert parsed is None
    assert error is None
