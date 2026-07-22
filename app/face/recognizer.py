import os
from datetime import date, datetime

import cv2

from app.extensions import db
from app.models import Attendance, Employee
from app.face.services import (
    get_dataset_dir,
    get_cascade_path
)


class RecognizerService:
    """
    Face Recognition Service
    """

    CONFIDENCE_THRESHOLD = 65

    @staticmethod
    def get_trainer_path():
        dataset = get_dataset_dir()

        return os.path.join(
            os.path.dirname(dataset),
            "trainer",
            "trainer.yml"
        )

    @staticmethod
    def load_recognizer():
        """
        Load trained LBPH recognizer.
        """

        trainer_path = RecognizerService.get_trainer_path()

        if not os.path.isfile(trainer_path):
            return None

        try:
            recognizer = cv2.face.LBPHFaceRecognizer_create()
            recognizer.read(trainer_path)
            return recognizer

        except Exception:
            return None

    @staticmethod
    def recognize_face_from_camera():
        """
        Returns:
            employee,
            confidence,
            message
        """

        recognizer = RecognizerService.load_recognizer()

        if recognizer is None:
            return (
                None,
                None,
                "Face recognition model is not trained."
            )

        cascade = get_cascade_path()

        if not os.path.isfile(cascade):
            return (
                None,
                None,
                "Haar Cascade XML file not found."
            )

        detector = cv2.CascadeClassifier(cascade)

        if detector.empty():
            return (
                None,
                None,
                "Unable to load Haar Cascade."
            )

        camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)

        if not camera.isOpened():
            camera.release()
            camera = cv2.VideoCapture(0)

        if not camera.isOpened():
            return (
                None,
                None,
                "Unable to open webcam."
            )

        recognized_employee = None
        best_confidence = 999.0

        try:

            while True:

                success, frame = camera.read()

                if not success:
                    continue

                gray = cv2.cvtColor(
                    frame,
                    cv2.COLOR_BGR2GRAY
                )

                faces = detector.detectMultiScale(
                    gray,
                    scaleFactor=1.2,
                    minNeighbors=5,
                    minSize=(100, 100)
                )

                for (x, y, w, h) in faces:

                    roi = gray[
                        y:y + h,
                        x:x + w
                    ]

                    roi = cv2.resize(
                        roi,
                        (200, 200)
                    )

                    try:

                        employee_id, confidence = recognizer.predict(roi)

                    except Exception:
                        continue

                    color = (0, 0, 255)
                    text = "Unknown"

                    if confidence <= RecognizerService.CONFIDENCE_THRESHOLD:

                        employee = db.session.get(
                            Employee,
                            employee_id
                        )

                        if employee:

                            color = (0, 255, 0)

                            text = (
                                f"{employee.full_name} "
                                f"({confidence:.1f})"
                            )

                            if confidence < best_confidence:

                                best_confidence = confidence
                                recognized_employee = employee

                    cv2.rectangle(
                        frame,
                        (x, y),
                        (x + w, y + h),
                        color,
                        2
                    )

                    cv2.putText(
                        frame,
                        text,
                        (x, y - 10),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.7,
                        color,
                        2
                    )

                cv2.putText(
                    frame,
                    "ENTER = Confirm   ESC = Cancel",
                    (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.7,
                    (255, 255, 0),
                    2
                )

                cv2.imshow(
                    "Face Recognition",
                    frame
                )

                key = cv2.waitKey(1) & 0xFF

                if key == 13:
                    break

                if key == 27:
                    recognized_employee = None
                    break

        finally:

            camera.release()
            cv2.destroyAllWindows()

        if recognized_employee is None:

            return (
                None,
                None,
                "No employee recognized."
            )

        return (
            recognized_employee,
            round(best_confidence, 2),
            None
        )

    @staticmethod
    def process_attendance(employee_id):
        """
        Automatic Check-In / Check-Out
        """

        today = date.today()

        attendance = Attendance.query.filter_by(
            employee_id=employee_id,
            attendance_date=today
        ).first()

        now = datetime.now()

        if attendance is None:

            attendance = Attendance(
                employee_id=employee_id,
                attendance_date=today,
                check_in=now,
                check_out=None,
                working_hours=None,
                status="Present",
                attendance_method="Face Recognition"
            )

            db.session.add(attendance)
            db.session.commit()

            return (
                "checked_in",
                "Check-In successful."
            )

        if attendance.check_out is None:

            attendance.check_out = now

            attendance.working_hours = round(
                (
                    attendance.check_out -
                    attendance.check_in
                ).total_seconds() / 3600,
                2
            )

            db.session.commit()

            return (
                "checked_out",
                f"Check-Out successful ({attendance.working_hours:.2f} hrs)."
            )

        return (
            "already_done",
            "Attendance already completed today."
        )

    @staticmethod
    def train_model():
        """
        Train LBPH model.
        """

        from app.face.trainer import TrainerService

        return TrainerService.train_model()