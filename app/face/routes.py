import os

from flask import (
    render_template,
    redirect,
    url_for,
    flash
)

from flask_login import (
    login_required,
    current_user
)

from app.face import face

from app.auth.decorators import admin_required
from app.extensions import db
from app.models import Employee

from app.face.services import (
    capture_faces,
    get_dataset_dir,
    get_cascade_path,
    DATASET_DIR
)
from app.face.trainer import TrainerService


@face.route("/")
@login_required
@admin_required
def index():
    """
    Face Recognition Dashboard
    """

    dataset_dir = get_dataset_dir()

    trainer_file = os.path.join(
        os.path.dirname(dataset_dir),
        "trainer",
        "trainer.yml"
    )

    os.makedirs(dataset_dir, exist_ok=True)

    employee_ids = set()
    total_samples = 0

    for filename in os.listdir(dataset_dir):

        if not filename.lower().endswith(".jpg"):
            continue

        total_samples += 1

        try:
            employee_ids.add(
                int(filename.split("_")[0])
            )
        except Exception:
            continue

    return render_template(
        "face/capture.html",
        total_profiles=len(employee_ids),
        total_samples=total_samples,
        model_trained=os.path.exists(trainer_file),
        employee_ids=sorted(employee_ids)
    )


@face.route("/train", methods=["POST"])
@login_required
@admin_required
def train():
    """
    Train Face Recognition Model
    """

    try:

        success = TrainerService.train_model()

        if success:

            dataset_dir = get_dataset_dir()

            sample_count = len([
                f for f in os.listdir(dataset_dir)
                if f.lower().endswith(".jpg")
            ])

            flash(
                f"Model trained successfully using {sample_count} images.",
                "success"
            )

        else:

            flash(
                "No face images found. Capture faces first.",
                "warning"
            )

    except Exception as e:

        flash(
            f"Training failed: {e}",
            "danger"
        )

    return redirect(
        url_for("face.index")
    )


@face.route("/capture/<int:employee_id>", methods=["POST"])
@login_required
@admin_required
def capture(employee_id):
    """
    Capture Face Samples
    """

    employee = db.session.get(
        Employee,
        employee_id
    )

    if employee is None:

        flash(
            "Employee not found.",
            "danger"
        )

        return redirect(
            url_for("employee.list_employee")
        )

    try:

        samples = capture_faces(employee_id)

    except Exception as e:

        flash(
            f"Capture failed: {e}",
            "danger"
        )

        return redirect(
            url_for("employee.list_employee")
        )

    if samples == -1:

        flash(
            "Haar Cascade XML file not found.",
            "danger"
        )

    elif samples == -2:

        flash(
            "Failed to load Haar Cascade classifier.",
            "danger"
        )

    elif samples == -3:

        flash(
            "Unable to access webcam.",
            "danger"
        )

    elif samples == -4:

        flash(
            "Unexpected error during face capture.",
            "danger"
        )

    elif samples > 0:

        employee.face_data_path = f"dataset/{employee_id}"

        db.session.commit()

        flash(
            f"{samples} face samples captured successfully.",
            "success"
        )

    else:

        flash(
            "No face detected. Please try again.",
            "warning"
        )

    return redirect(
        url_for("employee.list_employee")
    )