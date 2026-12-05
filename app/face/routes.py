import os

from flask import flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app.auth.decorators import admin_required
from app.extensions import db
from app.face import face
from app.face.recognizer import RecognizerService
from app.face.services import capture_faces, dataset_statistics, encodings_file
from app.face.trainer import TrainerService
from app.models import Employee
from app.services.audit_service import AuditService


@face.route("/")
@login_required
@admin_required
def index():
    """Face recognition administration dashboard."""
    stats = dataset_statistics()
    summary = TrainerService.model_summary()

    employees_with_faces = (
        Employee.query.filter(Employee.face_data_path.isnot(None))
        .order_by(Employee.first_name)
        .all()
    )

    return render_template(
        "face/capture.html",
        total_profiles=stats["profiles"],
        total_samples=stats["samples"],
        model_trained=summary["trained"],
        model_samples=summary["samples"],
        model_employees=summary["employees"],
        model_trained_at=summary["trained_at"],
        employees_with_faces=employees_with_faces,
    )


@face.route("/train", methods=["POST"])
@login_required
@admin_required
def train():
    """Train the encoding model from captured face samples."""
    try:
        result = TrainerService.train_model()
    except Exception as exc:
        flash(f"Training failed: {exc}", "danger")
        return redirect(url_for("face.index"))

    flash(
        result["message"],
        "success" if result["success"] else "warning",
    )
    if result["success"]:
        AuditService.log(
            f"Trained face model with {result['samples']} samples",
            "Face Recognition",
        )
        if result["skipped"]:
            flash(
                f"Skipped {result['skipped']} unusable sample image(s).",
                "info",
            )

    return redirect(url_for("face.index"))


@face.route("/capture/<int:employee_id>", methods=["POST"])
@login_required
@admin_required
def capture(employee_id):
    """Capture face samples for a single employee."""
    employee = db.session.get(Employee, employee_id)
    if employee is None:
        flash("Employee not found.", "danger")
        return redirect(url_for("employee.list_employee"))

    if not employee.is_active:
        flash("Cannot capture faces for a deactivated employee.", "warning")
        return redirect(url_for("employee.list_employee"))

    try:
        samples = capture_faces(employee_id)
    except Exception as exc:
        flash(f"Capture failed: {exc}", "danger")
        return redirect(url_for("employee.list_employee"))

    if samples <= 0:
        flash("No face detected. Please try again in good lighting.", "warning")
        return redirect(url_for("employee.list_employee"))

    employee.face_data_path = f"dataset/{employee_id}"
    db.session.commit()

    AuditService.log(
        f"Captured {samples} face sample(s) for {employee.employee_code}",
        "Face Recognition",
    )
    flash(
        f"{samples} face sample(s) captured for {employee.full_name}. "
        "Train the model to apply them.",
        "success",
    )
    return redirect(url_for("employee.list_employee"))


@face.route("/recognize", methods=["GET", "POST"])
@login_required
def recognize():
    """Run face-based check-in/check-out for the current user or any employee."""
    is_admin = current_user.role == "admin"
    summary = TrainerService.model_summary()

    if request.method == "POST":
        if not summary["trained"]:
            flash(
                "The face model has not been trained yet. Ask an "
                "administrator to capture and train face profiles.",
                "warning",
            )
            return redirect(url_for("face.recognize"))

        allowed_employee_id = None if is_admin else current_user.id

        try:
            result = RecognizerService.recognize_from_camera(
                allowed_employee_id=allowed_employee_id
            )
        except Exception as exc:
            flash(f"Face recognition failed: {exc}", "danger")
            return redirect(url_for("face.recognize"))

        flash(result["message"], result["category"])
        return redirect(url_for("face.recognize"))

    model_exists = os.path.isfile(encodings_file())
    return render_template(
        "face/recognize.html",
        is_admin=is_admin,
        model_trained=summary["trained"],
        model_samples=summary["samples"],
        model_employees=summary["employees"],
        model_exists=model_exists,
    )
