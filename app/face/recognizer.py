"""Recognise employees from a webcam feed and record face attendance."""

import time

import cv2
import numpy as np
from flask import current_app

from app.attendance.services import AttendanceService
from app.extensions import db
from app.face.services import open_camera, release_camera
from app.face.trainer import TrainerService
from app.models import Employee
from app.models.constants import AttendanceMethod


class RecognizerService:
    """Compare live faces against the trained encoding model."""

    DEFAULT_TOLERANCE = 0.5
    SCALE = 0.5

    @staticmethod
    def load_model():
        return TrainerService.load_model()

    @staticmethod
    def _face_recognition():
        try:
            import face_recognition
        except Exception as exc:  # pragma: no cover - environment issue
            raise RuntimeError(
                "face_recognition is not available. Install the face "
                "recognition dependencies from requirements.txt."
            ) from exc
        return face_recognition

    @staticmethod
    def recognize_frame(frame, model=None, tolerance=None):
        """Return a list of matches for a single BGR frame.

        Each match contains ``employee_id`` (``None`` when the nearest face is
        outside the tolerance), ``distance`` and a pixel ``location``.
        """
        face_recognition = RecognizerService._face_recognition()
        model = model or RecognizerService.load_model()
        if model is None:
            return []

        tolerance = (
            float(tolerance)
            if tolerance is not None
            else float(
                current_app.config.get(
                    "FACE_MATCH_THRESHOLD",
                    RecognizerService.DEFAULT_TOLERANCE,
                )
            )
        )

        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        small = cv2.resize(
            rgb,
            (0, 0),
            fx=RecognizerService.SCALE,
            fy=RecognizerService.SCALE,
        )

        locations = face_recognition.face_locations(small)
        encodings = face_recognition.face_encodings(small, locations)

        known_encodings = model["encodings"]
        known_ids = model["employee_ids"]
        inverse_scale = int(round(1 / RecognizerService.SCALE))

        matches = []
        for location, encoding in zip(locations, encodings):
            distances = face_recognition.face_distance(
                known_encodings, encoding
            )
            best_index = int(np.argmin(distances))
            best_distance = float(distances[best_index])

            top, right, bottom, left = location
            matches.append(
                {
                    "employee_id": (
                        known_ids[best_index]
                        if best_distance <= tolerance
                        else None
                    ),
                    "distance": best_distance,
                    "location": (
                        top * inverse_scale,
                        right * inverse_scale,
                        bottom * inverse_scale,
                        left * inverse_scale,
                    ),
                }
            )
        return matches

    @staticmethod
    def process_attendance(employee_id):
        """Toggle check-in/check-out for a recognised employee."""
        record = AttendanceService.get_today_record(employee_id)

        if record is None or record.check_in is None:
            return AttendanceService.check_in(
                employee_id,
                method=AttendanceMethod.FACE,
                require_face=False,
            )

        if record.check_out is None:
            return AttendanceService.check_out(employee_id, require_face=False)

        return {
            "success": False,
            "record": record,
            "message": "Attendance is already completed for today.",
            "category": "warning",
        }

    @staticmethod
    def recognize_from_camera(
        allowed_employee_id=None,
        max_seconds=30,
        tolerance=None,
    ):
        """Open the webcam, recognise the first matching face and record it.

        When ``allowed_employee_id`` is given only that employee is accepted
        (used so employees can only mark their own attendance).
        """
        model = RecognizerService.load_model()
        if model is None:
            raise RuntimeError(
                "The face model has not been trained yet. Ask an "
                "administrator to capture and train face profiles."
            )

        camera = open_camera()
        started = time.monotonic()
        deadline = started + max_seconds

        try:
            while time.monotonic() < deadline:
                ok, frame = camera.read()
                if not ok:
                    continue

                frame = cv2.flip(frame, 1)
                matches = RecognizerService.recognize_frame(
                    frame, model=model, tolerance=tolerance
                )

                for match in matches:
                    top, right, bottom, left = match["location"]
                    matched_id = match["employee_id"]

                    if matched_id is None:
                        colour = (0, 165, 255)
                        label = "Unknown"
                    elif allowed_employee_id and matched_id != allowed_employee_id:
                        colour = (0, 0, 255)
                        label = "Not authorised"
                    else:
                        colour = (0, 200, 0)
                        label = "Match"

                    cv2.rectangle(frame, (left, top), (right, bottom), colour, 2)
                    cv2.putText(
                        frame,
                        f"{label} {match['distance']:.2f}",
                        (left, max(top - 10, 20)),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.6,
                        colour,
                        2,
                    )

                accepted = next(
                    (
                        match
                        for match in matches
                        if match["employee_id"] is not None
                        and (
                            allowed_employee_id is None
                            or match["employee_id"] == allowed_employee_id
                        )
                    ),
                    None,
                )

                cv2.putText(
                    frame,
                    "Look at the camera - ESC to cancel",
                    (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.7,
                    (255, 255, 255),
                    2,
                )
                cv2.imshow("Face Attendance", frame)

                if cv2.waitKey(1) & 0xFF == 27:
                    return {
                        "success": False,
                        "matched": False,
                        "employee_id": None,
                        "message": "Face recognition cancelled.",
                        "category": "info",
                    }

                if accepted is not None:
                    employee = db.session.get(
                        Employee, accepted["employee_id"]
                    )
                    attendance = RecognizerService.process_attendance(
                        accepted["employee_id"]
                    )
                    name = employee.full_name if employee else "Employee"
                    return {
                        "success": attendance["success"],
                        "matched": True,
                        "employee_id": accepted["employee_id"],
                        "employee_name": name,
                        "message": f"{name}: {attendance['message']}",
                        "category": attendance["category"],
                    }
        finally:
            release_camera(camera)
            cv2.destroyAllWindows()

        return {
            "success": False,
            "matched": False,
            "employee_id": None,
            "message": (
                "No registered face was recognised. Make sure the face model "
                "is trained and your face is well lit."
            ),
            "category": "warning",
        }
