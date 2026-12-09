from flask import Blueprint, flash, jsonify, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user

from database import db
from database.models import User
from services.notification_service import (
    get_unread_count,
    get_user_notifications,
    mark_all_notifications_read,
    mark_notification_read,
)
from utils.helpers import WARDS

auth_bp = Blueprint("auth", __name__)


def _dashboard_url_for_role(role: str) -> str:
    if role == "admin":
        return url_for("admin.dashboard")
    if role == "worker":
        return url_for("worker.dashboard")
    return url_for("citizen.dashboard")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(_dashboard_url_for_role(current_user.role))

    if request.method == "POST":
        email = (request.form.get("email") or "").strip().lower()
        password = request.form.get("password") or ""
        remember = bool(request.form.get("remember"))

        user = User.query.filter_by(email=email).first()
        if not user or not user.check_password(password):
            flash("Invalid email or password.", "danger")
            return render_template("auth/login.html")

        if user.role != "citizen":
            flash(
                f"Please use the {user.role.title()} Login portal for this account.",
                "warning",
            )
            return redirect(
                url_for("auth.admin_login" if user.role == "admin" else "auth.worker_login")
            )

        if not user.is_active_account:
            flash("This account has been deactivated. Contact support.", "danger")
            return render_template("auth/login.html")

        login_user(user, remember=remember)
        flash(f"Welcome back, {user.name}!", "success")
        next_page = request.args.get("next")
        return redirect(next_page or url_for("citizen.dashboard"))

    return render_template("auth/login.html")


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(_dashboard_url_for_role(current_user.role))

    if request.method == "POST":
        name = (request.form.get("name") or "").strip()
        email = (request.form.get("email") or "").strip().lower()
        phone = (request.form.get("phone") or "").strip()
        ward = (request.form.get("ward") or WARDS[0]).strip()
        address = (request.form.get("address") or "").strip()
        password = request.form.get("password") or ""
        confirm_password = request.form.get("confirm_password") or ""

        if not name or not email or not password:
            flash("Name, email, and password are required.", "danger")
            return render_template("auth/register.html", wards=WARDS)

        if len(password) < 6:
            flash("Password must be at least 6 characters long.", "danger")
            return render_template("auth/register.html", wards=WARDS)

        if password != confirm_password:
            flash("Passwords do not match.", "danger")
            return render_template("auth/register.html", wards=WARDS)

        if User.query.filter_by(email=email).first():
            flash("An account with this email already exists.", "warning")
            return render_template("auth/register.html", wards=WARDS)

        user = User(
            name=name,
            email=email,
            phone=phone,
            role="citizen",
            ward=ward,
            address=address,
        )
        user.set_password(password)
        db.session.add(user)
        db.session.commit()

        login_user(user)
        flash("Account created successfully! Welcome to NagarGlow.", "success")
        return redirect(url_for("citizen.dashboard"))

    return render_template("auth/register.html", wards=WARDS)


@auth_bp.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if current_user.is_authenticated:
        return redirect(_dashboard_url_for_role(current_user.role))

    if request.method == "POST":
        email = (request.form.get("email") or "").strip().lower()
        password = request.form.get("password") or ""

        user = User.query.filter_by(email=email, role="admin").first()
        if not user or not user.check_password(password):
            flash("Invalid administrator credentials.", "danger")
            return render_template("auth/admin_login.html")

        if not user.is_active_account:
            flash("Administrator account is inactive.", "danger")
            return render_template("auth/admin_login.html")

        login_user(user)
        flash(f"Signed in to Municipal Command Center as {user.name}.", "success")
        return redirect(url_for("admin.dashboard"))

    return render_template("auth/admin_login.html")


@auth_bp.route("/worker/login", methods=["GET", "POST"])
def worker_login():
    if current_user.is_authenticated:
        return redirect(_dashboard_url_for_role(current_user.role))

    if request.method == "POST":
        email = (request.form.get("email") or "").strip().lower()
        password = request.form.get("password") or ""

        user = User.query.filter_by(email=email, role="worker").first()
        if not user or not user.check_password(password):
            flash("Invalid field technician credentials.", "danger")
            return render_template("auth/worker_login.html")

        if not user.is_active_account:
            flash("Technician account is deactivated.", "danger")
            return render_template("auth/worker_login.html")

        login_user(user)
        flash(f"Field portal ready. Welcome, {user.name}!", "success")
        return redirect(url_for("worker.dashboard"))

    return render_template("auth/worker_login.html")


@auth_bp.route("/logout")
@login_required
def logout():
    logout_user()
    flash("You have been signed out.", "info")
    return redirect(url_for("index"))


@auth_bp.route("/api/notifications", methods=["GET"])
@login_required
def list_notifications():
    notes = get_user_notifications(current_user.id, limit=15)
    unread = get_unread_count(current_user.id)
    return jsonify(
        {
            "unread_count": unread,
            "notifications": [n.to_dict() for n in notes],
        }
    )


@auth_bp.route("/api/notifications/<int:notification_id>/read", methods=["POST"])
@login_required
def read_notification(notification_id: int):
    ok = mark_notification_read(notification_id, current_user.id)
    return jsonify({"success": ok, "unread_count": get_unread_count(current_user.id)})


@auth_bp.route("/api/notifications/read-all", methods=["POST"])
@login_required
def read_all_notifications():
    count = mark_all_notifications_read(current_user.id)
    return jsonify({"success": True, "marked": count, "unread_count": 0})
