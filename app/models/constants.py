class AttendanceStatus:
    PRESENT = "Present"
    ABSENT = "Absent"
    LATE = "Late"
    HALF_DAY = "Half Day"
    LEAVE = "On Leave"

    CHOICES = [
        (PRESENT, "Present"),
        (ABSENT, "Absent"),
        (LATE, "Late"),
        (HALF_DAY, "Half Day"),
        (LEAVE, "On Leave"),
    ]


class LeaveStatus:
    PENDING = "Pending"
    APPROVED = "Approved"
    REJECTED = "Rejected"
    CANCELLED = "Cancelled"

    CHOICES = [
        (PENDING, "Pending"),
        (APPROVED, "Approved"),
        (REJECTED, "Rejected"),
        (CANCELLED, "Cancelled"),
    ]


class LeaveType:
    CASUAL = "Casual Leave"
    SICK = "Sick Leave"
    ANNUAL = "Annual Leave"
    UNPAID = "Unpaid Leave"

    CHOICES = [
        (CASUAL, "Casual Leave"),
        (SICK, "Sick Leave"),
        (ANNUAL, "Annual Leave"),
        (UNPAID, "Unpaid Leave"),
    ]


class AttendanceMethod:
    MANUAL = "Manual"
    FACE = "Face Recognition"
    SYSTEM = "Auto"

    CHOICES = [
        (MANUAL, "Manual"),
        (FACE, "Face Recognition"),
        (SYSTEM, "Auto"),
    ]


class UserRole:
    ADMIN = "admin"
    EMPLOYEE = "employee"

    CHOICES = [
        (ADMIN, "Admin"),
        (EMPLOYEE, "Employee"),
    ]

