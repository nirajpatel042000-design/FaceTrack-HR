"""Face capture and shared helpers.

Captured samples are stored as individual JPG crops in ``instance/dataset``
using the ``<employee_id>_<sample>.jpg`` naming convention.  Training reads
those crops, encodes them with ``face_recognition`` and writes a small
pickle model to ``instance/trainer/encodings.pkl``.
"""

import os
import time
from pathlib import Path

import cv2
from flask import current_app

LOGGER_TAG = "[FaceRecognition]"

DEFAULT_CAMERA_INDEXES = [0, 1, 2]
DEFAULT_SAMPLES = 100
DEFAULT_FACE_SIZE = (200, 200)
MIN_FACE_SIZE = 80
BLUR_THRESHOLD = 60.0

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png"}


def dataset_dir():
    """Return (and create) the directory containing captured face crops."""
    path = Path(current_app.instance_path) / "dataset"
    path.mkdir(parents=True, exist_ok=True)
    return str(path)


def trainer_dir():
    """Return (and create) the directory containing trained models."""
    path = Path(current_app.instance_path) / "trainer"
    path.mkdir(parents=True, exist_ok=True)
    return str(path)


def encodings_file():
    """Path of the pickled face-encoding model."""
    return os.path.join(trainer_dir(), "encodings.pkl")


def cascade_path():
    """Return the Haar cascade path, falling back to OpenCV's bundled file."""
    configured = (
        Path(current_app.static_folder)
        / "haarcascade"
        / "haarcascade_frontalface_default.xml"
    )
    if configured.is_file():
        return str(configured)
    return str(
        Path(cv2.data.haarcascades) / "haarcascade_frontalface_default.xml"
    )


def load_detector():
    """Load the Haar cascade face detector used for sample capture."""
    xml = cascade_path()
    if not os.path.isfile(xml):
        raise FileNotFoundError(f"Haar cascade not found: {xml}")

    detector = cv2.CascadeClassifier(xml)
    if detector.empty():
        raise RuntimeError("Invalid Haar cascade XML file.")

    return detector


def open_camera():
    """Open the first available webcam."""
    for index in DEFAULT_CAMERA_INDEXES:
        camera = cv2.VideoCapture(index, cv2.CAP_DSHOW)
        if not camera.isOpened():
            camera.release()
            camera = cv2.VideoCapture(index)

        if camera.isOpened():
            camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
            camera.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            current_app.logger.info("%s Camera %s opened.", LOGGER_TAG, index)
            time.sleep(0.4)
            return camera

        camera.release()

    raise RuntimeError(
        "No webcam detected. Connect a camera and grant camera permissions."
    )


def release_camera(camera):
    """Release a webcam handle if it is open."""
    if camera is not None:
        try:
            if camera.isOpened():
                camera.release()
        except Exception:  # pragma: no cover - best effort cleanup
            pass


def remove_old_samples(employee_id):
    """Delete previously captured samples for one employee."""
    folder = dataset_dir()
    deleted = 0
    prefix = f"{employee_id}_"

    for filename in os.listdir(folder):
        if filename.startswith(prefix) and filename.lower().endswith(".jpg"):
            try:
                os.remove(os.path.join(folder, filename))
                deleted += 1
            except OSError:
                pass

    current_app.logger.info(
        "%s Removed %s old samples for employee %s.",
        LOGGER_TAG,
        deleted,
        employee_id,
    )
    return deleted


def variance_of_laplacian(image):
    """Return the variance of the Laplacian (a simple blur score)."""
    return float(cv2.Laplacian(image, cv2.CV_64F).var())


def is_good_face(face):
    """Heuristically validate a captured face crop."""
    if face is None or getattr(face, "size", 0) == 0:
        return False

    height, width = face.shape[:2]
    if height < MIN_FACE_SIZE or width < MIN_FACE_SIZE:
        return False

    if variance_of_laplacian(face) < BLUR_THRESHOLD:
        return False

    return True


def capture_faces(employee_id, max_samples=None):
    """Capture face samples for an employee from the default webcam.

    Returns the number of saved samples.  Press ``ESC`` in the preview window
    to stop early.
    """
    detector = load_detector()
    camera = open_camera()

    remove_old_samples(employee_id)

    folder = dataset_dir()
    sample_count = 0
    limit = int(
        max_samples
        or current_app.config.get("FACE_SAMPLE_COUNT", DEFAULT_SAMPLES)
    )

    try:
        while True:
            ok, frame = camera.read()
            if not ok:
                continue

            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            faces = detector.detectMultiScale(
                gray,
                scaleFactor=1.2,
                minNeighbors=5,
                minSize=(MIN_FACE_SIZE, MIN_FACE_SIZE),
            )

            for (x, y, w, h) in faces:
                face = gray[y:y + h, x:x + w]
                face = cv2.resize(face, DEFAULT_FACE_SIZE)

                if not is_good_face(face):
                    continue

                sample_count += 1
                cv2.imwrite(
                    os.path.join(folder, f"{employee_id}_{sample_count}.jpg"),
                    face,
                )

                cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)

            cv2.putText(
                frame,
                f"Samples: {sample_count}/{limit}  (ESC to stop)",
                (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 255, 0),
                2,
            )
            cv2.imshow("Face Capture", frame)

            key = cv2.waitKey(1) & 0xFF
            if key == 27 or sample_count >= limit:
                break
    finally:
        release_camera(camera)
        cv2.destroyAllWindows()

    current_app.logger.info(
        "%s Captured %s samples for employee %s.",
        LOGGER_TAG,
        sample_count,
        employee_id,
    )
    return sample_count


def _dataset_files():
    folder = dataset_dir()
    return [
        filename
        for filename in sorted(os.listdir(folder))
        if Path(filename).suffix.lower() in IMAGE_EXTENSIONS
    ]


def dataset_statistics():
    """Return counts of face profiles and sample images."""
    employee_ids = set()
    total_samples = 0

    for filename in _dataset_files():
        total_samples += 1
        try:
            employee_ids.add(int(filename.split("_", 1)[0]))
        except (ValueError, IndexError):
            continue

    return {
        "profiles": len(employee_ids),
        "samples": total_samples,
        "employee_ids": sorted(employee_ids),
    }


# Backwards-compatible aliases used by older modules.
def get_dataset_dir():
    return dataset_dir()


def get_cascade_path():
    return cascade_path()
