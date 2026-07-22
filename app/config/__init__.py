"""
Application-level configuration constants.

These settings control business rules and should be customised per deployment.
They are separate from Flask/DB config (see config.py at project root).
"""

from datetime import time

# =============================================================================
# Attendance
# =============================================================================

# Work day start time (used for late threshold)
WORK_START_TIME: time = time(9, 0, 0)

# Employees arriving after this time are marked "Late"
LATE_AFTER: time = time(9, 15, 0)

# -----------------------------------------------------------------------------
# Face Recognition
# -----------------------------------------------------------------------------

# Maximum face sample images to capture per employee
MAX_FACE_IMAGES: int = 100

# -----------------------------------------------------------------------------
# Employee
# -----------------------------------------------------------------------------

# Default password assigned to newly created employees
DEFAULT_EMPLOYEE_PASSWORD: str = "Employee@123"

# Maximum file size for profile photo uploads (bytes)
MAX_UPLOAD_SIZE: int = 5 * 1024 * 1024  # 5 MB

# -----------------------------------------------------------------------------
# Pagination
# -----------------------------------------------------------------------------

# Default items per page for list views
ITEMS_PER_PAGE: int = 20

