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
from database.models import StreetlightPole
from services.complaint_service import (
    create_complaint,
    get_citizen_stats,
    get_complaint_by_id,
    get_complaint_by_ticket,
    list_complaints,
    submit_citizen_rating,
    upvote_complaint,
)
from utils.decorators import citizen_required
from utils.helpers import CATEGORIES, PRIORITIES, WARDS
from utils.image_handler import save_base64_image, save_uploaded_image

citizen_bp = Blueprint("citizen", __name__)


@citizen_bp.route("/dashboard")
@citizen_required
def dashboard():
    stats = get_citizen_stats(current_user.id)
    recent_complaints = list_complaints(citizen_id=current_user.id)[:5]
    return render_template(
        "citizen/dashboard.html",
        stats=stats,
        recent_complaints=recent_complaints,
    )


@citizen_bp.route("/report", methods=["GET", "POST"])
@citizen_required
def report():
    poles = [p.to_dict() for p in StreetlightPole.query.order_by(StreetlightPole.pole_code.asc()).all()]
    if request.method == "POST":
        title = (request.form.get("title") or "").strip()
        description = (request.form.get("description") or "").strip()
        category = request.form.get("category") or CATEGORIES[0]
        priority = request.form.get("priority") or "medium"
        address = (request.form.get("address") or "").strip()
        ward = request.form.get("ward") or (current_user.ward or WARDS[0])
        pole_number = (request.form.get("pole_number") or "").strip()
        latitude = request.form.get("latitude")
        longitude = request.form.get("longitude")

        if not title or not description or not address:
            flash("Please provide a title, description, and street address.", "danger")
            return render_template(
                "citizen/report.html",
                categories=CATEGORIES,
                priorities=PRIORITIES,
                wards=WARDS,
                poles=poles,
            )

        image_path = None
        uploaded_file = request.files.get("photo")
        if uploaded_file and uploaded_file.filename:
            image_path = save_uploaded_image(
                uploaded_file, current_app.config["UPLOAD_FOLDER"], "complaints"
            )
        elif request.form.get("captured_image"):
            image_path = save_base64_image(
                request.form.get("captured_image"),
                current_app.config["UPLOAD_FOLDER"],
                "complaints",
            )

        complaint = create_complaint(
            citizen_id=current_user.id,
            title=title,
            description=description,
            category=category,
            priority=priority,
            address=address,
            ward=ward,
            pole_number=pole_number,
            latitude=latitude,
            longitude=longitude,
            image_path=image_path,
        )

        flash(
            f"Complaint submitted successfully! Your tracking ID is {complaint.ticket_id}.",
            "success",
        )
        return redirect(
            url_for("citizen.complaint_details", complaint_id=complaint.id)
        )

    return render_template(
        "citizen/report.html",
        categories=CATEGORIES,
        priorities=PRIORITIES,
        wards=WARDS,
        poles=poles,
    )


@citizen_bp.route("/complaints")
@citizen_required
def my_complaints():
    status = request.args.get("status", "all")
    search = request.args.get("search", "")
    complaints = list_complaints(
        citizen_id=current_user.id, status=status, search=search
    )
    return render_template(
        "citizen/my_complaints.html",
        complaints=complaints,
        selected_status=status,
        search_term=search,
    )


@citizen_bp.route("/complaints/<int:complaint_id>")
@citizen_required
def complaint_details(complaint_id: int):
    complaint = get_complaint_by_id(complaint_id)
    if not complaint:
        abort(404)
    if complaint.citizen_id != current_user.id:
        abort(403)
    return render_template("citizen/complaint_details.html", complaint=complaint)


@citizen_bp.route("/complaints/<int:complaint_id>/rate", methods=["POST"])
@citizen_required
def rate_complaint(complaint_id: int):
    complaint = get_complaint_by_id(complaint_id)
    if not complaint:
        abort(404)
    if complaint.citizen_id != current_user.id:
        abort(403)
    if complaint.status != "resolved":
        flash("Ratings can only be submitted once a repair is resolved.", "warning")
        return redirect(url_for("citizen.complaint_details", complaint_id=complaint.id))

    rating = request.form.get("rating", type=int) or 5
    feedback = request.form.get("feedback") or ""
    submit_citizen_rating(complaint, current_user.id, rating, feedback)
    flash("Thank you for verifying the repair! Your rating has been recorded.", "success")
    return redirect(url_for("citizen.complaint_details", complaint_id=complaint.id))


@citizen_bp.route("/complaints/<int:complaint_id>/confirm", methods=["POST"])
@citizen_required
def confirm_outage(complaint_id: int):
    complaint = get_complaint_by_id(complaint_id)
    if not complaint:
        abort(404)
    upvote_complaint(complaint)
    flash(
        f"Confirmed outage for {complaint.ticket_id} ({complaint.upvotes} affected residents).",
        "info",
    )
    return redirect(request.referrer or url_for("citizen.track_complaint", ticket_id=complaint.ticket_id))


@citizen_bp.route("/track", methods=["GET", "POST"])
@citizen_required
def track_complaint():
    ticket_id = (
        request.form.get("ticket_id") or request.args.get("ticket_id") or ""
    ).strip()
    complaint = None
    searched = bool(ticket_id)

    if ticket_id:
        found = get_complaint_by_ticket(ticket_id)
        if found and found.citizen_id == current_user.id:
            complaint = found
        elif found:
            flash(
                "Ticket found, showing public status summary.",
                "info",
            )
            complaint = found
        else:
            flash(f"No complaint found with ticket ID '{ticket_id}'.", "warning")

    my_recent = list_complaints(citizen_id=current_user.id)[:5]
    return render_template(
        "citizen/track_complaint.html",
        complaint=complaint,
        ticket_id=ticket_id,
        searched=searched,
        my_recent=my_recent,
        is_public_view=False,
    )


@citizen_bp.route("/profile", methods=["GET", "POST"])
@citizen_required
def profile():
    stats = get_citizen_stats(current_user.id)
    if request.method == "POST":
        name = (request.form.get("name") or "").strip()
        phone = (request.form.get("phone") or "").strip()
        ward = (request.form.get("ward") or "").strip()
        address = (request.form.get("address") or "").strip()
        new_password = request.form.get("new_password") or ""

        if not name:
            flash("Name cannot be empty.", "danger")
            return render_template("citizen/profile.html", wards=WARDS, stats=stats)

        current_user.name = name
        current_user.phone = phone
        current_user.ward = ward or current_user.ward
        current_user.address = address

        if new_password:
            if len(new_password) < 6:
                flash("New password must be at least 6 characters.", "danger")
                return render_template("citizen/profile.html", wards=WARDS, stats=stats)
            current_user.set_password(new_password)

        db.session.commit()
        flash("Profile updated successfully.", "success")
        return redirect(url_for("citizen.profile"))

    return render_template("citizen/profile.html", wards=WARDS, stats=stats)
