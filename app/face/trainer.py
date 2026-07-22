import os
import tempfile

import cv2
import numpy as np
from PIL import Image
from flask import current_app

from app.face.services import DATASET_DIR, CASCADE_PATH


class TrainerService:
    @staticmethod
    def train_model():
        """
        Train the LBPH Face Recognizer using images stored in DATASET_DIR.

        Dataset filename format:
            employeeId_imageNumber.jpg
            Example:
                1_1.jpg
                1_2.jpg
                5_18.jpg

        Returns:
            True  -> Training successful
            False -> Training failed
        """

        dataset_path = DATASET_DIR
        base_dir = os.path.dirname(dataset_path)
        trainer_path = os.path.join(base_dir, "trainer")
        trainer_file = os.path.join(trainer_path, "trainer.yml")

        os.makedirs(trainer_path, exist_ok=True)

        # -------------------------------
        # Validate dataset folder
        # -------------------------------
        if not os.path.exists(dataset_path):
            current_app.logger.error(
                f"[Trainer] Dataset folder not found: {dataset_path}"
            )
            return False

        # -------------------------------
        # Validate OpenCV Face Module
        # -------------------------------
        if not hasattr(cv2, "face"):
            current_app.logger.error(
                "[Trainer] OpenCV Contrib (cv2.face) is not installed."
            )
            return False

        recognizer = cv2.face.LBPHFaceRecognizer_create()

        # -------------------------------
        # Load Haar Cascade
        # -------------------------------
        face_cascade = cv2.CascadeClassifier(CASCADE_PATH)

        if face_cascade.empty():
            current_app.logger.error(
                f"[Trainer] Failed to load Haar Cascade:\n{CASCADE_PATH}"
            )
            return False

        # -------------------------------
        # Read Dataset Images
        # -------------------------------
        image_paths = [
            os.path.join(dataset_path, file)
            for file in sorted(os.listdir(dataset_path))
            if file.lower().endswith(
                (".jpg", ".jpeg", ".png")
            )
        ]

        if not image_paths:
            current_app.logger.warning(
                "[Trainer] Dataset folder is empty."
            )
            return False

        face_samples = []
        ids = []

        # -------------------------------
        # Process Images
        # -------------------------------
        for image_path in image_paths:

            try:

                pil_image = Image.open(image_path).convert("L")

                image_np = np.array(
                    pil_image,
                    dtype="uint8"
                )

                if image_np.size == 0:
                    continue

                filename = os.path.basename(image_path)

                try:
                    employee_id = int(
                        filename.split("_")[0]
                    )
                except ValueError:
                    current_app.logger.warning(
                        f"[Trainer] Invalid filename skipped: {filename}"
                    )
                    continue

                faces = face_cascade.detectMultiScale(
                    image_np,
                    scaleFactor=1.1,
                    minNeighbors=5,
                    minSize=(100, 100)
                )

                if len(faces) != 1:
                    current_app.logger.warning(
                        f"[Trainer] Skipped {filename} "
                        f"(Detected {len(faces)} faces)"
                    )
                    continue

                x, y, w, h = faces[0]

                face_samples.append(
                    image_np[y:y + h, x:x + w]
                )

                ids.append(employee_id)

            except Exception as error:

                current_app.logger.error(
                    f"[Trainer] Error processing "
                    f"{image_path}: {error}"
                )

                continue

        # -------------------------------
        # Validate Training Data
        # -------------------------------
        if len(face_samples) == 0:

            current_app.logger.warning(
                "[Trainer] No valid face samples found."
            )

            return False

        if len(face_samples) < 10:

            current_app.logger.warning(
                f"[Trainer] Only {len(face_samples)} "
                f"samples found. Minimum recommended is 10."
            )

        current_app.logger.info(
            f"[Trainer] "
            f"{len(face_samples)} face samples | "
            f"{len(set(ids))} employees"
        )

        # -------------------------------
        # Train Model
        # -------------------------------
        try:

            recognizer.train(
                face_samples,
                np.array(ids)
            )

        except Exception as error:

            current_app.logger.error(
                f"[Trainer] Training failed: {error}"
            )

            return False

        # -------------------------------
        # Save Model Safely
        # -------------------------------
        try:

            with tempfile.NamedTemporaryFile(
                dir=trainer_path,
                suffix=".yml",
                delete=False
            ) as temp_file:

                temp_path = temp_file.name

            recognizer.save(temp_path)

            validator = cv2.face.LBPHFaceRecognizer_create()

            validator.read(temp_path)

            labels = validator.getLabels()

            if labels is None or len(labels) == 0:
                raise ValueError(
                    "Validation failed. Empty model."
                )

            os.replace(
                temp_path,
                trainer_file
            )

            current_app.logger.info(
                "[Trainer] Model trained successfully."
            )

            current_app.logger.info(
                f"[Trainer] Saved to: {trainer_file}"
            )

            return True

        except Exception as error:

            current_app.logger.error(
                f"[Trainer] Failed to save model: {error}"
            )

            if "temp_path" in locals():

                if os.path.exists(temp_path):
                    os.remove(temp_path)

            return False