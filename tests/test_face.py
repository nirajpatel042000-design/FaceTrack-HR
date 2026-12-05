"""Face capture, training and recognition helper tests."""

import pickle
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from app.face.recognizer import RecognizerService
from app.face.services import dataset_statistics
from app.face.trainer import TrainerService


def _dataset_path(app):
    path = Path(app.instance_path) / "dataset"
    path.mkdir(parents=True, exist_ok=True)
    return path


def _trainer_path(app):
    path = Path(app.instance_path) / "trainer"
    path.mkdir(parents=True, exist_ok=True)
    return path


def test_dataset_statistics_empty(app):
    stats = dataset_statistics()
    assert stats == {"profiles": 0, "samples": 0, "employee_ids": []}


def test_dataset_statistics_counts_samples(app):
    dataset = _dataset_path(app)
    for name in ["1_1.jpg", "1_2.jpg", "2_1.jpg", "notes.txt"]:
        (dataset / name).write_bytes(b"not-a-real-image")

    stats = dataset_statistics()

    assert stats["profiles"] == 2
    assert stats["samples"] == 3
    assert stats["employee_ids"] == [1, 2]


def test_model_summary_when_untrained(app):
    summary = TrainerService.model_summary()
    assert summary == {
        "trained": False,
        "samples": 0,
        "employees": 0,
        "trained_at": None,
    }


def test_model_summary_reads_pickled_model(app):
    trainer = _trainer_path(app)
    payload = {
        "encodings": [np.zeros(128, dtype=np.float64)],
        "employee_ids": [7],
        "sample_count": 1,
        "trained_at": "2025-01-01T09:00:00",
    }
    with open(trainer / "encodings.pkl", "wb") as handle:
        pickle.dump(payload, handle)

    summary = TrainerService.model_summary()

    assert summary["trained"] is True
    assert summary["samples"] == 1
    assert summary["employees"] == 1
    assert summary["trained_at"] == "2025-01-01T09:00:00"


def test_training_without_samples_returns_failure(app):
    result = TrainerService.train_model()

    assert result["success"] is False
    assert "No face images" in result["message"]


def test_training_skips_images_without_faces(app):
    dataset = _dataset_path(app)
    Image.new("RGB", (60, 60), color="black").save(dataset / "1_1.jpg")

    result = TrainerService.train_model()

    assert result["success"] is False
    assert result["skipped"] == 1
    assert "No usable faces" in result["message"]


def test_recognize_frame_without_model_returns_no_matches(app):
    frame = np.zeros((120, 160, 3), dtype=np.uint8)

    assert RecognizerService.recognize_frame(frame) == []


def test_admin_face_dashboard(client, admin, login):
    login("admin", "Admin@123")
    response = client.get("/face/")

    assert response.status_code == 200
    assert b"Face Recognition" in response.data


def test_employee_cannot_open_face_admin(client, employee, login):
    login("EMP000001", "Employee@123")
    response = client.get("/face/")

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/dashboard/")


def test_employee_can_open_face_check_in(client, employee, login):
    login("EMP000001", "Employee@123")
    response = client.get("/face/recognize")

    assert response.status_code == 200
    assert b"Face Attendance" in response.data


def test_face_check_in_without_model_warns(client, employee, login):
    login("EMP000001", "Employee@123")
    response = client.post("/face/recognize", follow_redirects=True)

    assert response.status_code == 200
    assert b"has not been trained" in response.data


def test_admin_training_without_samples_warns(client, admin, login):
    login("admin", "Admin@123")
    response = client.post("/face/train", follow_redirects=True)

    assert response.status_code == 200
    assert b"No face images found" in response.data


def test_capture_for_unknown_employee_redirects(client, admin, login):
    login("admin", "Admin@123")
    response = client.post("/face/capture/9999", follow_redirects=True)

    assert response.status_code == 200
    assert b"Employee not found" in response.data


def test_capture_for_deactivated_employee_is_refused(
    client, admin, employee, login
):
    employee.is_active = False
    from app.extensions import db

    db.session.commit()

    login("admin", "Admin@123")
    response = client.post(
        f"/face/capture/{employee.id}", follow_redirects=True
    )

    assert response.status_code == 200
    assert b"deactivated employee" in response.data
