import cv2
import os


class CameraService:
    """
    Camera utility service for FaceTrack-HR.
    """

    @staticmethod
    def get_camera(index=0, width=640, height=480):
        """
        Open the webcam.

        Returns:
            cv2.VideoCapture object

        Raises:
            RuntimeError if camera cannot be opened.
        """

        camera = cv2.VideoCapture(index, cv2.CAP_DSHOW)

        if not camera.isOpened():
            camera = cv2.VideoCapture(index)

        if not camera.isOpened():
            raise RuntimeError("Unable to open webcam.")

        camera.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        camera.set(cv2.CAP_PROP_FRAME_HEIGHT, height)

        return camera

    @staticmethod
    def release_camera(camera):
        """
        Release webcam safely.
        """

        if camera is not None:
            try:
                if camera.isOpened():
                    camera.release()
            except Exception:
                pass

        cv2.destroyAllWindows()

    @staticmethod
    def load_detector(cascade_path):
        """
        Load Haar Cascade classifier.

        Raises:
            FileNotFoundError
            RuntimeError
        """

        if not os.path.exists(cascade_path):
            raise FileNotFoundError(
                f"Haar Cascade not found:\n{cascade_path}"
            )

        detector = cv2.CascadeClassifier(cascade_path)

        if detector.empty():
            raise RuntimeError(
                "Failed to load Haar Cascade classifier."
            )

        return detector

    @staticmethod
    def detect_face(frame, detector):
        """
        Detect faces in a frame.

        Returns:
            faces, gray
        """

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        faces = detector.detectMultiScale(
            gray,
            scaleFactor=1.2,
            minNeighbors=5,
            minSize=(100, 100)
        )

        return faces, gray

    @staticmethod
    def read_frame(camera):
        """
        Read a frame from webcam.

        Returns:
            success, frame
        """

        if camera is None:
            return False, None

        return camera.read()

    @staticmethod
    def draw_face(frame, x, y, w, h, color=(0, 255, 0)):
        """
        Draw rectangle around detected face.
        """

        cv2.rectangle(
            frame,
            (x, y),
            (x + w, y + h),
            color,
            2
        )

    @staticmethod
    def put_text(frame, text, x=10, y=30):
        """
        Draw text on frame.
        """

        cv2.putText(
            frame,
            text,
            (x, y),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0, 255, 0),
            2,
            cv2.LINE_AA
        )

    @staticmethod
    def show(window_name, frame):
        """
        Display frame.
        """

        cv2.imshow(window_name, frame)

    @staticmethod
    def wait_key(delay=1):
        """
        Wait for keyboard input.

        Returns pressed key.
        """

        return cv2.waitKey(delay) & 0xFF