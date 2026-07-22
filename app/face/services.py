import os
import time
from pathlib import Path

import cv2
from flask import current_app


LOGGER_TAG = "[FaceRecognition]"

DEFAULT_CAMERA_INDEXES = [0, 1, 2]
DEFAULT_FACE_SIZE = (200, 200)
DEFAULT_SAMPLES = 100


def dataset_dir():
    """Return dataset directory."""

    path = Path(current_app.instance_path) / "dataset"
    path.mkdir(parents=True, exist_ok=True)
    return str(path)


def trainer_dir():
    """Return trainer directory."""

    path = Path(current_app.instance_path) / "trainer"
    path.mkdir(parents=True, exist_ok=True)
    return str(path)


def trainer_file():
    """Return trainer model path."""

    return os.path.join(
        trainer_dir(),
        "trainer.yml"
    )


def cascade_path():
    """Return Haar Cascade XML."""

    return str(
        Path(current_app.static_folder)
        / "haarcascade"
        / "haarcascade_frontalface_default.xml"
    )


def load_detector():
    """Load Haar Cascade."""

    xml = cascade_path()

    if not os.path.isfile(xml):
        raise FileNotFoundError(
            f"Haar Cascade not found:\n{xml}"
        )

    detector = cv2.CascadeClassifier(xml)

    if detector.empty():
        raise RuntimeError(
            "Invalid Haar Cascade XML."
        )

    return detector


def open_camera():
    """Automatically detect webcam."""

    for index in DEFAULT_CAMERA_INDEXES:

        camera = cv2.VideoCapture(index, cv2.CAP_DSHOW)

        if not camera.isOpened():
            camera.release()
            camera = cv2.VideoCapture(index)

        if camera.isOpened():

            camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
            camera.set(cv2.CAP_PROP_BUFFERSIZE, 1)

            current_app.logger.info(
                f"{LOGGER_TAG} Camera {index} opened."
            )

            time.sleep(0.5)

            return camera

        camera.release()

    raise RuntimeError(
        "No webcam detected."
    )


def remove_old_samples(employee_id):
    """Delete previous samples."""

    folder = dataset_dir()

    deleted = 0

    for file in os.listdir(folder):

        if (
            file.startswith(f"{employee_id}_")
            and file.lower().endswith(".jpg")
        ):

            try:
                os.remove(
                    os.path.join(folder, file)
                )

                deleted += 1

            except OSError:
                pass

    current_app.logger.info(
        f"{LOGGER_TAG} Removed {deleted} old samples."
    )

    return deleted


def variance_of_laplacian(image):
    """Calculate blur score."""

    return float(
        cv2.Laplacian(
            image,
            cv2.CV_64F
        ).var()
    )


def is_good_face(face):
    """Validate face quality."""

    if face is None:
        return False

    if face.size == 0:
        return False

    h, w = face.shape[:2]

    if h < 100 or w < 100:
        return False

    if variance_of_laplacian(face) < 100:
        return False

    return True


def capture_faces(employee_id):
    """
    Capture face samples.

    Returns:
        int = number of samples captured
    """

    detector = load_detector()

    camera = open_camera()

    remove_old_samples(employee_id)

    folder = dataset_dir()

    sample_count = 0

    try:

        while True:

            ret, frame = camera.read()

            if not ret:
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

                face = gray[
                    y:y+h,
                    x:x+w
                ]

                face = cv2.resize(
                    face,
                    DEFAULT_FACE_SIZE
                )

                if not is_good_face(face):
                    continue

                sample_count += 1

                filename = os.path.join(
                    folder,
                    f"{employee_id}_{sample_count}.jpg"
                )

                cv2.imwrite(
                    filename,
                    face
                )

                cv2.rectangle(
                    frame,
                    (x, y),
                    (x + w, y + h),
                    (0, 255, 0),
                    2
                )

                cv2.putText(
                    frame,
                    f"{sample_count}/{DEFAULT_SAMPLES}",
                    (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.8,
                    (0, 255, 0),
                    2
                )

            cv2.imshow(
                "Face Capture",
                frame
            )

            key = cv2.waitKey(1) & 0xFF

            if key == 27:
                break

            if sample_count >= DEFAULT_SAMPLES:
                break

    finally:

        camera.release()

        cv2.destroyAllWindows()

    current_app.logger.info(
        f"{LOGGER_TAG} Captured {sample_count} samples."
    )

    return sample_count


# ------------------------------------------------------------------
# Compatibility with existing routes.py and trainer.py
# ------------------------------------------------------------------

DATASET_DIR = str(Path(__file__).resolve().parents[2] / "instance" / "dataset")

CASCADE_PATH = str(
    Path(__file__).resolve().parents[2]
    / "app"
    / "static"
    / "haarcascade"
    / "haarcascade_frontalface_default.xml"
)

def get_dataset_dir():
    """Compatibility wrapper."""
    return dataset_dir()


def get_cascade_path():
    """Compatibility wrapper."""
    return cascade_path()