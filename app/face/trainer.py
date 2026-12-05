"""Train and load the ``face_recognition`` encoding model."""

import os
import pickle
import tempfile

from flask import current_app

from app.face.services import dataset_dir, encodings_file, trainer_dir
from app.utils import utcnow


class TrainerService:
    """Build a face-encoding model from the captured dataset."""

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
    def load_model():
        """Load the pickled model, or ``None`` when it has not been trained."""
        path = encodings_file()
        if not os.path.isfile(path):
            return None

        try:
            with open(path, "rb") as handle:
                model = pickle.load(handle)
        except Exception:
            current_app.logger.exception("Could not read face model: %s", path)
            return None

        if not model.get("encodings"):
            return None
        return model

    @staticmethod
    def model_summary():
        """Return human-friendly information about the current model."""
        model = TrainerService.load_model()
        if model is None:
            return {
                "trained": False,
                "samples": 0,
                "employees": 0,
                "trained_at": None,
            }
        return {
            "trained": True,
            "samples": int(model.get("sample_count", len(model["encodings"]))),
            "employees": len(set(model.get("employee_ids", []))),
            "trained_at": model.get("trained_at"),
        }

    @staticmethod
    def _encoding_for_image(face_recognition, image):
        """Return one encoding for an image, or ``None`` when no face is found."""
        locations = face_recognition.face_locations(image)
        if locations:
            # Use the largest detected face (sample crops should contain one).
            location = max(
                locations,
                key=lambda box: (box[2] - box[0]) * (box[1] - box[3]),
            )
            encodings = face_recognition.face_encodings(
                image, known_face_locations=[location]
            )
        else:
            encodings = face_recognition.face_encodings(image)

        return encodings[0] if encodings else None

    @staticmethod
    def train_model():
        """Encode every dataset image and atomically replace the model file.

        Returns a result dictionary with ``success`` plus counters.
        """
        face_recognition = TrainerService._face_recognition()
        folder = dataset_dir()

        image_files = sorted(
            filename
            for filename in os.listdir(folder)
            if filename.lower().endswith((".jpg", ".jpeg", ".png"))
        )

        if not image_files:
            return {
                "success": False,
                "message": "No face images found. Capture faces first.",
                "samples": 0,
                "employees": 0,
                "skipped": 0,
            }

        encodings = []
        employee_ids = []
        skipped = 0

        for filename in image_files:
            try:
                employee_id = int(filename.split("_", 1)[0])
            except (ValueError, IndexError):
                skipped += 1
                continue

            path = os.path.join(folder, filename)
            try:
                image = face_recognition.load_image_file(path)
                encoding = TrainerService._encoding_for_image(
                    face_recognition, image
                )
            except Exception:
                current_app.logger.exception(
                    "Could not encode face sample: %s", path
                )
                encoding = None

            if encoding is None:
                skipped += 1
                continue

            encodings.append(encoding)
            employee_ids.append(employee_id)

        if not encodings:
            return {
                "success": False,
                "message": (
                    "No usable faces were found in the dataset. Re-capture "
                    "face samples in good lighting."
                ),
                "samples": 0,
                "employees": 0,
                "skipped": skipped,
            }

        payload = {
            "encodings": encodings,
            "employee_ids": employee_ids,
            "sample_count": len(encodings),
            "trained_at": utcnow().isoformat(timespec="seconds"),
        }

        # Write to a temporary file first so a crash cannot corrupt the model.
        target_dir = trainer_dir()
        handle = tempfile.NamedTemporaryFile(
            "wb", dir=target_dir, suffix=".pkl", delete=False
        )
        try:
            with handle:
                pickle.dump(payload, handle)
            os.replace(handle.name, encodings_file())
        finally:
            if os.path.exists(handle.name):
                os.remove(handle.name)

        employee_count = len(set(employee_ids))
        current_app.logger.info(
            "Face model trained: %s encodings for %s employees (%s skipped).",
            len(encodings),
            employee_count,
            skipped,
        )

        return {
            "success": True,
            "message": (
                f"Model trained successfully with {len(encodings)} face "
                f"sample(s) across {employee_count} employee(s)."
            ),
            "samples": len(encodings),
            "employees": employee_count,
            "skipped": skipped,
        }
