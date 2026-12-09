from flask import (
    Blueprint,
    Response,
    abort,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    url_for,
)
from flask_login import current_user

from database import db
from database.models import Complaint, StreetlightPole, User, utcnow
from services.analytics_service import (
    export_complaints_csv,
    get_analytics_payload,
    get_dashboard_metrics,
)
from services.assignment_service import (
    assign_worker_to_complaint,
    auto_assign_complaint,
    get_ranked_workers_for_complaint,
    get_worker_active_load,
)
from services.complaint_service import (
    get_complaint_by_id,
    list_complaints,
    update_complaint_status,
)
from utils.decorators import admin_required
from utils.gps import validate_coordinates
from utils.helpers import (
    LAMP_TYPES,
    POLE_STATUSES,
    PRIORITIES,
    SPECIALIZATIONS,
    STATUSES,
    WARDS,
)

admin_bp = Blueprint("admin", __name__)


@admin_bp.route("/dashboard")
@admin_required
def dashboard():
    metrics = get_dashboard_metrics()
    recent_complaints = list_complaints()[:8]
    pending_complaints = list_complaints(status="pending")[:5]
    return render_template(
        "admin/dashboard.html",
        metrics=metrics,
        recent_complaints=recent_complaints,
        pending_complaints=pending_complaints,
    )


@admin_bp.route("/complaints")
@admin_required
def complaints():
    status = request.args.get("status", "all")
    priority = request.args.get("priority", "all")
    ward = request.args.get("ward", "all")
    search = request.args.get("search", "")

    items = list_complaints(
        status=status, priority=priority, ward=ward, search=search
    )
    return render_template(
        "admin/complaints.html",
        complaints=items,
        statuses=STATUSES,
        priorities=PRIORITIES,
        wards=WARDS,
        selected_status=status,
        selected_priority=priority,
        selected_ward=ward,
        search_term=search,
    )


@admin_bp.route("/complaints/auto-dispatch-all", methods=["POST"])
@admin_required
def auto_dispatch_all():
    pending_items = Complaint.query.filter_by(status="pending").order_by(Complaint.created_at.asc()).all()
    dispatched = 0
    for item in pending_items:
        worker = auto_assign_complaint(item, assigned_by_id=current_user.id)
        if worker:
            dispatched += 1
    if dispatched:
        flash(f"Auto-dispatched {dispatched} pending complaint(s) to optimal field crews.", "success")
    else:
        flash("No pending complaints or available field technicians to dispatch.", "warning")
    return redirect(request.referrer or url_for("admin.dashboard"))


@admin_bp.route("/complaints/<int:complaint_id>", methods=["GET", "POST"])
@admin_required
def complaint_details(complaint_id: int):
    complaint = get_complaint_by_id(complaint_id)
    if not complaint:
        abort(404)

    if request.method == "POST":
        new_status = request.form.get("status")
        new_priority = request.form.get("priority")
        note = request.form.get("note")

        if new_priority in PRIORITIES:
            complaint.priority = new_priority

        if new_status in STATUSES and new_status != complaint.status:
            update_complaint_status(
                complaint,
                new_status=new_status,
                updated_by_id=current_user.id,
                note=note,
            )
            flash(f"Complaint {complaint.ticket_id} updated to {new_status}.", "success")
        else:
            db.session.commit()
            flash(f"Complaint {complaint.ticket_id} details updated.", "success")

        return redirect(url_for("admin.complaint_details", complaint_id=complaint.id))

    return render_template(
        "admin/complaint_details.html",
        complaint=complaint,
        statuses=STATUSES,
        priorities=PRIORITIES,
    )


@admin_bp.route("/live-map")
@admin_required
def live_map():
    complaints_list = Complaint.query.order_by(Complaint.created_at.desc()).all()
    workers_list = User.query.filter_by(role="worker", is_active_account=True).all()
    poles_list = StreetlightPole.query.all()
    return render_template(
        "admin/live_map.html",
        complaints=[c.to_dict() for c in complaints_list],
        workers=[w.to_dict() for w in workers_list],
        poles=[p.to_dict() for p in poles_list],
    )


@admin_bp.route("/api/map-data")
@admin_required
def api_map_data():
    complaints_list = Complaint.query.order_by(Complaint.created_at.desc()).all()
    workers_list = User.query.filter_by(role="worker", is_active_account=True).all()
    poles_list = StreetlightPole.query.all()
    return jsonify(
        {
            "complaints": [c.to_dict() for c in complaints_list],
            "workers": [w.to_dict() for w in workers_list],
            "poles": [p.to_dict() for p in poles_list],
        }
    )


@admin_bp.route("/poles", methods=["GET", "POST"])
@admin_required
def poles():
    if request.method == "POST":
        action = request.form.get("action")
        if action == "add_pole":
            pole_code = (request.form.get("pole_code") or "").strip().upper()
            ward = (request.form.get("ward") or WARDS[0]).strip()
            location_name = (request.form.get("location_name") or "").strip()
            lamp_type = (request.form.get("lamp_type") or LAMP_TYPES[0]).strip()
            wattage = request.form.get("wattage", type=int) or 90
            csr_partner = (request.form.get("csr_partner") or "Municipal Smart Grid").strip()
            lat = request.form.get("latitude")
            lng = request.form.get("longitude")
            valid_coords, lat_f, lng_f = validate_coordinates(lat, lng)

            if not pole_code or not location_name:
                flash("Pole Code and Location Name are required.", "danger")
            elif StreetlightPole.query.filter_by(pole_code=pole_code).first():
                flash(f"Pole {pole_code} is already registered.", "warning")
            else:
                pole = StreetlightPole(
                    pole_code=pole_code,
                    ward=ward,
                    location_name=location_name,
                    latitude=lat_f if valid_coords else 28.6139,
                    longitude=lng_f if valid_coords else 77.2090,
                    wattage=wattage,
                    lamp_type=lamp_type,
                    controller_id=f"IOT-{pole_code}",
                    status="operational",
                    energy_kwh_saved_monthly=round(wattage * 0.45, 1),
                    csr_partner=csr_partner,
                    last_inspected_at=utcnow(),
                )
                db.session.add(pole)
                db.session.commit()
                flash(f"Smart Pole {pole_code} added to municipal asset registry.", "success")
        elif action == "update_status":
            pole_id = request.form.get("pole_id", type=int)
            new_status = request.form.get("status")
            pole = db.session.get(StreetlightPole, pole_id) if pole_id else None
            if pole and new_status in POLE_STATUSES:
                pole.status = new_status
                pole.last_inspected_at = utcnow()
                db.session.commit()
                flash(f"Pole {pole.pole_code} status set to {new_status}.", "info")
        return redirect(url_for("admin.poles"))

    selected_ward = request.args.get("ward", "all")
    selected_status = request.args.get("status", "all")
    query = StreetlightPole.query
    if selected_ward != "all":
        query = query.filter_by(ward=selected_ward)
    if selected_status != "all":
        query = query.filter_by(status=selected_status)
    all_poles = query.order_by(StreetlightPole.pole_code.asc()).all()
    metrics = get_dashboard_metrics()
    return render_template(
        "admin/poles.html",
        poles=all_poles,
        metrics=metrics,
        wards=WARDS,
        lamp_types=LAMP_TYPES,
        pole_statuses=POLE_STATUSES,
        selected_ward=selected_ward,
        selected_status=selected_status,
    )


@admin_bp.route("/workers", methods=["GET", "POST"])
@admin_required
def workers():
    if request.method == "POST":
        worker_id = request.form.get("worker_id", type=int)
        action = request.form.get("action")
        worker = db.session.get(User, worker_id) if worker_id else None
        if worker and worker.role == "worker":
            if action == "toggle_availability":
                worker.is_available = not worker.is_available
                db.session.commit()
                flash(
                    f"{worker.name} is now {'Available' if worker.is_available else 'Busy/Offline'}.",
                    "info",
                )
            elif action == "toggle_active":
                worker.is_active_account = not worker.is_active_account
                db.session.commit()
                flash(
                    f"{worker.name} account {'activated' if worker.is_active_account else 'deactivated'}.",
                    "warning",
                )
        return redirect(url_for("admin.workers"))

    all_workers = User.query.filter_by(role="worker").order_by(User.name.asc()).all()
    worker_rows = [
        {
            "worker": w,
            "active_load": get_worker_active_load(w.id),
            "resolved_count": Complaint.query.filter_by(
                worker_id=w.id, status="resolved"
            ).count(),
        }
        for w in all_workers
    ]
    return render_template("admin/workers.html", worker_rows=worker_rows)


@admin_bp.route("/workers/add", methods=["GET", "POST"])
@admin_required
def add_worker():
    if request.method == "POST":
        name = (request.form.get("name") or "").strip()
        email = (request.form.get("email") or "").strip().lower()
        phone = (request.form.get("phone") or "").strip()
        ward = (request.form.get("ward") or WARDS[0]).strip()
        specialization = (request.form.get("specialization") or SPECIALIZATIONS[0]).strip()
        password = request.form.get("password") or "worker123"
        lat = request.form.get("latitude")
        lng = request.form.get("longitude")

        if not name or not email:
            flash("Worker name and email are required.", "danger")
            return render_template(
                "admin/add_worker.html",
                wards=WARDS,
                specializations=SPECIALIZATIONS,
            )

        if User.query.filter_by(email=email).first():
            flash("A user with this email already exists.", "warning")
            return render_template(
                "admin/add_worker.html",
                wards=WARDS,
                specializations=SPECIALIZATIONS,
            )

        valid_coords, lat_f, lng_f = validate_coordinates(lat, lng)
        worker = User(
            name=name,
            email=email,
            phone=phone,
            role="worker",
            ward=ward,
            specialization=specialization,
            is_available=True,
            latitude=lat_f if valid_coords else 28.6139,
            longitude=lng_f if valid_coords else 77.2090,
        )
        worker.set_password(password)
        db.session.add(worker)
        db.session.commit()

        flash(f"Field technician {worker.name} added successfully.", "success")
        return redirect(url_for("admin.workers"))

    return render_template(
        "admin/add_worker.html",
        wards=WARDS,
        specializations=SPECIALIZATIONS,
    )


@admin_bp.route("/assign/<int:complaint_id>", methods=["GET", "POST"])
@admin_required
def assign_worker(complaint_id: int):
    complaint = get_complaint_by_id(complaint_id)
    if not complaint:
        abort(404)

    if request.method == "POST":
        if request.form.get("auto_assign") == "1":
            assigned = auto_assign_complaint(complaint, assigned_by_id=current_user.id)
            if assigned:
                flash(
                    f"{complaint.ticket_id} auto-assigned to {assigned.name}.",
                    "success",
                )
            else:
                flash("No active workers available for auto-assignment.", "warning")
            return redirect(url_for("admin.complaint_details", complaint_id=complaint.id))

        worker_id = request.form.get("worker_id", type=int)
        note = request.form.get("note")
        worker = db.session.get(User, worker_id) if worker_id else None
        if not worker or worker.role != "worker":
            flash("Please select a valid field technician.", "danger")
        else:
            assign_worker_to_complaint(
                complaint, worker, assigned_by_id=current_user.id, note=note
            )
            flash(
                f"{complaint.ticket_id} assigned to {worker.name}.",
                "success",
            )
            return redirect(url_for("admin.complaint_details", complaint_id=complaint.id))

    ranked_workers = get_ranked_workers_for_complaint(complaint)
    return render_template(
        "admin/assign_worker.html",
        complaint=complaint,
        ranked_workers=ranked_workers,
    )


@admin_bp.route("/analytics")
@admin_required
def analytics():
    payload = get_analytics_payload()
    return render_template("admin/analytics.html", analytics=payload)


@admin_bp.route("/reports")
@admin_required
def reports():
    status = request.args.get("status", "all")
    ward = request.args.get("ward", "all")
    priority = request.args.get("priority", "all")
    items = list_complaints(status=status, ward=ward, priority=priority)
    metrics = get_dashboard_metrics()
    return render_template(
        "admin/reports.html",
        complaints=items,
        metrics=metrics,
        statuses=STATUSES,
        wards=WARDS,
        priorities=PRIORITIES,
        selected_status=status,
        selected_ward=ward,
        selected_priority=priority,
    )


@admin_bp.route("/reports/export")
@admin_required
def export_reports():
    status = request.args.get("status", "all")
    ward = request.args.get("ward", "all")
    priority = request.args.get("priority", "all")
    items = list_complaints(status=status, ward=ward, priority=priority)
    csv_data = export_complaints_csv(items)
    return Response(
        csv_data,
        mimetype="text/csv",
        headers={
            "Content-Disposition": "attachment; filename=nagarglow_complaints_report.csv"
        },
    )
