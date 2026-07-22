"""Unit tests for utility functions."""

import pytest
from app.employee.utils import validate_password_strength


class TestPasswordValidation:
    """Tests for validate_password_strength."""

    def test_valid_password(self):
        is_valid, error = validate_password_strength("Strong@123")
        assert is_valid is True
        assert error is None

    def test_too_short(self):
        is_valid, error = validate_password_strength("Ab1@")
        assert is_valid is False
        assert "at least 8 characters" in error

    def test_no_uppercase(self):
        is_valid, error = validate_password_strength("weakpass1@")
        assert is_valid is False
        assert "uppercase" in error

    def test_no_lowercase(self):
        is_valid, error = validate_password_strength("WEAKPASS1@")
        assert is_valid is False
        assert "lowercase" in error

    def test_no_digit(self):
        is_valid, error = validate_password_strength("Strong@Pass")
        assert is_valid is False
        assert "digit" in error

    def test_no_special_char(self):
        is_valid, error = validate_password_strength("StrongPass1")
        assert is_valid is False
        assert "special character" in error

    def test_empty_password(self):
        is_valid, error = validate_password_strength("")
        assert is_valid is False
        assert "at least 8 characters" in error

    def test_none_password(self):
        is_valid, error = validate_password_strength(None)
        assert is_valid is False
        assert "at least 8 characters" in error

