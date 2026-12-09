from flask import (
    Blueprint,
    abort,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)
from flask_login import current_user

from database import db
from database.models import Complaint
from services.complaint_service import (
    get_complaint_by_id,
    list_complaints,
    update_complaint_status,
)
from utils.decorators import worker_required
from utils.image_handler import save_base64_image, save_uploaded_image

worker_bp = Blueprint("worker", __name__)


@worker_bp.route("/dashboard")
@worker_required
def dashboard():
    assigned = Complaint.query.filter_by(
        worker_id=current_user.id, status="assigned"
    ).count()
    in_progress = Complaint.query.filter_by(
        worker_id=current_user.id, status="in_progress"
    ).count()
    completed = Complaint.query.filter_by(
        worker_id=current_user.id, status="resolved"
    ).count()
    active_tasks = (
        Complaint.query.filter(
            Complaint.worker_id == current_user.id,
            Complaint.status.in_(["assigned", "in_progress"]),
        )
        .order_by(Complaint.created_at.desc())
        .limit(6)
        .all()
    )
    return render_template(
        "worker/dashboard.html",
        stats={
            "assigned": assigned,
            "in_progress": in_progress,
            "completed": completed,
            "total_active": assigned + in_progress,
        },
        active_tasks=active_tasks,
    )


@worker_bp.route("/availability", methods=["POST"])
@worker_required
def toggle_availability():
    current_user.is_available = not current_user.is_available
    db.session.commit()
    flash(
        f"Duty status set to {'Available' if current_user.is_available else 'Busy / Off-Shift'}.",
        "info",
    )
    return redirect(request.referrer or url_for("worker.dashboard"))


@worker_bp.route("/tasks")
@worker_required
def assigned_tasks():
    status = request.args.get("status", "active")
    if status == "active":
        tasks = (
            Complaint.query.filter(
                Complaint.worker_id == current_user.id,
                Complaint.status.in_(["assigned", "in_progress"]),
            )
            .order_by(Complaint.created_at.desc())
            .all()
        )
    else:
        tasks = list_complaints(worker_id=current_user.id, status=status)

    return render_template(
        "worker/assigned_tasks.html",
        tasks=tasks,
        selected_status=status,
    )


@worker_bp.route("/tasks/<int:complaint_id>")
@worker_required
def task_details(complaint_id: int):
    task = get_complaint_by_id(complaint_id)
    if not task:
        abort(404)
    if task.worker_id != current_user.id:
        abort(403)
    return render_template("worker/task_details.html", task=task)


@worker_bp.route("/tasks/<int:complaint_id>/update", methods=["GET", "POST"])
@worker_required
def update_status(complaint_id: int):
    task = get_complaint_by_id(complaint_id)
    if not task:
        abort(404)
    if task.worker_id != current_user.id:
        abort(403)

    if request.method == "POST":
        new_status = request.form.get("status")
        note = (request.form.get("note") or "").strip()
        resolution_notes = (request.form.get("resolution_notes") or "").strip()
        parts_replaced = (request.form.get("parts_replaced") or "").strip()

        if new_status not in ("in_progress", "resolved"):
            flash("Invalid status transition selected.", "danger")
            return render_template("worker/update_status.html", task=task)

        repair_image_path = None
        uploaded = request.files.get("repair_photo")
        if uploaded and uploaded.filename:
            repair_image_path = save_uploaded_image(
                uploaded, current_app.config["UPLOAD_FOLDER"], "repairs"
            )
        elif request.form.get("captured_repair_image"):
            repair_image_path = save_base64_image(
                request.form.get("captured_repair_image"),
                current_app.config["UPLOAD_FOLDER"],
                "repairs",
            )

        update_complaint_status(
            task,
            new_status=new_status,
            updated_by_id=current_user.id,
            note=note or resolution_notes,
            repair_image_path=repair_image_path,
            resolution_notes=resolution_notes or note,
            parts_replaced=parts_replaced,
        )

        flash(
            f"Task {task.ticket_id} updated to {new_status.replace('_', ' ').title()}.",
            "success",
        )
        if new_status == "resolved":
            return redirect(url_for("worker.completed_tasks"))
        return redirect(url_for("worker.task_details", complaint_id=task.id))

    return render_template("worker/update_status.html", task=task)


@worker_bp.route("/completed")
@worker_required
def completed_tasks():
    tasks = (
        Complaint.query.filter_by(worker_id=current_user.id, status="resolved")
        .order_by(Complaint.resolved_at.desc())
        .all()
    )
    return render_template("worker/completed_tasks.html", tasks=tasks)
