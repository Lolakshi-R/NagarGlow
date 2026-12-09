from datetime import datetime, timedelta, timezone
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

from database import db, login_manager


def utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


SLA_HOURS_MAP = {
    "critical": 4,
    "high": 12,
    "medium": 24,
    "low": 48,
}


class User(UserMixin, db.Model):
    """Represents Citizens, Field Workers, and Municipal Admins."""

    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False, index=True)
    phone = db.Column(db.String(20), nullable=True)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="citizen", index=True)

    ward = db.Column(db.String(80), nullable=True, default="Ward 1")
    address = db.Column(db.String(255), nullable=True)
    specialization = db.Column(db.String(100), nullable=True, default="General Lighting")

    is_active_account = db.Column(db.Boolean, default=True, nullable=False)
    is_available = db.Column(db.Boolean, default=True, nullable=False)
    latitude = db.Column(db.Float, nullable=True)
    longitude = db.Column(db.Float, nullable=True)

    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    submitted_complaints = db.relationship(
        "Complaint",
        foreign_keys="Complaint.citizen_id",
        back_populates="citizen",
        lazy="dynamic",
    )
    assigned_complaints = db.relationship(
        "Complaint",
        foreign_keys="Complaint.worker_id",
        back_populates="worker",
        lazy="dynamic",
    )
    notifications = db.relationship(
        "Notification",
        back_populates="user",
        lazy="dynamic",
        cascade="all, delete-orphan",
    )

    @property
    def is_active(self):
        return self.is_active_account

    def set_password(self, password: str) -> None:
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "email": self.email,
            "phone": self.phone,
            "role": self.role,
            "ward": self.ward,
            "specialization": self.specialization,
            "is_available": self.is_available,
            "latitude": self.latitude,
            "longitude": self.longitude,
        }

    def __repr__(self) -> str:
        return f"<User {self.id} {self.email} ({self.role})>"


@login_manager.user_loader
def load_user(user_id: str):
    return db.session.get(User, int(user_id))


class StreetlightPole(db.Model):
    """Smart streetlight asset inventory with IoT node & PPP/CSR corridor metadata."""

    __tablename__ = "streetlight_poles"

    id = db.Column(db.Integer, primary_key=True)
    pole_code = db.Column(db.String(40), unique=True, nullable=False, index=True)
    ward = db.Column(db.String(80), nullable=False, index=True)
    location_name = db.Column(db.String(200), nullable=False)
    latitude = db.Column(db.Float, nullable=False)
    longitude = db.Column(db.Float, nullable=False)

    wattage = db.Column(db.Integer, nullable=False, default=90)
    lamp_type = db.Column(db.String(80), nullable=False, default="Smart LED 90W")
    controller_id = db.Column(db.String(60), nullable=True)
    status = db.Column(db.String(30), nullable=False, default="operational", index=True)
    energy_kwh_saved_monthly = db.Column(db.Float, nullable=False, default=38.5)
    csr_partner = db.Column(db.String(120), nullable=True, default="Municipal Smart Grid")

    last_inspected_at = db.Column(db.DateTime, default=utcnow, nullable=True)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "pole_code": self.pole_code,
            "ward": self.ward,
            "location_name": self.location_name,
            "latitude": self.latitude,
            "longitude": self.longitude,
            "wattage": self.wattage,
            "lamp_type": self.lamp_type,
            "controller_id": self.controller_id,
            "status": self.status,
            "energy_kwh_saved_monthly": self.energy_kwh_saved_monthly,
            "csr_partner": self.csr_partner,
        }

    def __repr__(self) -> str:
        return f"<StreetlightPole {self.pole_code} [{self.status}]>"


class Complaint(db.Model):
    """Represents a civic streetlight / public lighting complaint."""

    __tablename__ = "complaints"

    id = db.Column(db.Integer, primary_key=True)
    ticket_id = db.Column(db.String(30), unique=True, nullable=False, index=True)

    citizen_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    worker_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True, index=True)

    title = db.Column(db.String(160), nullable=False)
    description = db.Column(db.Text, nullable=False)
    category = db.Column(db.String(60), nullable=False, default="Streetlight Outage")
    priority = db.Column(db.String(20), nullable=False, default="medium", index=True)
    status = db.Column(db.String(30), nullable=False, default="pending", index=True)

    address = db.Column(db.String(255), nullable=False)
    ward = db.Column(db.String(80), nullable=False, default="Ward 1")
    pole_number = db.Column(db.String(50), nullable=True)
    latitude = db.Column(db.Float, nullable=True)
    longitude = db.Column(db.Float, nullable=True)

    image_path = db.Column(db.String(255), nullable=True)
    repair_image_path = db.Column(db.String(255), nullable=True)
    resolution_notes = db.Column(db.Text, nullable=True)
    parts_replaced = db.Column(db.String(200), nullable=True)

    upvotes = db.Column(db.Integer, nullable=False, default=1)
    sla_hours = db.Column(db.Integer, nullable=False, default=24)
    sla_due_at = db.Column(db.DateTime, nullable=True)
    is_escalated = db.Column(db.Boolean, nullable=False, default=False)

    citizen_rating = db.Column(db.Integer, nullable=True)
    citizen_feedback = db.Column(db.String(300), nullable=True)

    assigned_at = db.Column(db.DateTime, nullable=True)
    started_at = db.Column(db.DateTime, nullable=True)
    resolved_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False, index=True)
    updated_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    citizen = db.relationship(
        "User", foreign_keys=[citizen_id], back_populates="submitted_complaints"
    )
    worker = db.relationship(
        "User", foreign_keys=[worker_id], back_populates="assigned_complaints"
    )
    timeline = db.relationship(
        "ComplaintTimeline",
        back_populates="complaint",
        order_by="ComplaintTimeline.created_at.asc()",
        cascade="all, delete-orphan",
    )

    @property
    def computed_sla_due(self) -> datetime:
        if self.sla_due_at:
            return self.sla_due_at
        hours = self.sla_hours or SLA_HOURS_MAP.get(self.priority, 24)
        base = self.created_at or utcnow()
        return base + timedelta(hours=hours)

    @property
    def is_sla_breached(self) -> bool:
        due = self.computed_sla_due
        if self.status in ("resolved", "rejected"):
            if self.resolved_at:
                return self.resolved_at > due
            return False
        return utcnow() > due

    @property
    def sla_status_label(self) -> str:
        if self.status == "resolved":
            return "Closed Late" if self.is_sla_breached else "Within SLA"
        if self.status == "rejected":
            return "Closed"
        if self.is_escalated or self.is_sla_breached:
            return "SLA Breached"
        return "On Track"

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "ticket_id": self.ticket_id,
            "title": self.title,
            "description": self.description,
            "category": self.category,
            "priority": self.priority,
            "status": self.status,
            "address": self.address,
            "ward": self.ward,
            "pole_number": self.pole_number,
            "latitude": self.latitude,
            "longitude": self.longitude,
            "image_path": self.image_path,
            "repair_image_path": self.repair_image_path,
            "upvotes": self.upvotes,
            "is_escalated": self.is_escalated or self.is_sla_breached,
            "sla_status": self.sla_status_label,
            "citizen_rating": self.citizen_rating,
            "citizen_name": self.citizen.name if self.citizen else None,
            "worker_name": self.worker.name if self.worker else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "resolved_at": self.resolved_at.isoformat() if self.resolved_at else None,
        }

    def __repr__(self) -> str:
        return f"<Complaint {self.ticket_id} [{self.status}]>"


class ComplaintTimeline(db.Model):
    """Audit trail of status transitions and notes for a complaint."""

    __tablename__ = "complaint_timeline"

    id = db.Column(db.Integer, primary_key=True)
    complaint_id = db.Column(
        db.Integer, db.ForeignKey("complaints.id"), nullable=False, index=True
    )
    updated_by_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    status = db.Column(db.String(30), nullable=False)
    note = db.Column(db.String(300), nullable=False)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    complaint = db.relationship("Complaint", back_populates="timeline")
    updated_by = db.relationship("User")


class Notification(db.Model):
    """In-app notifications for citizens, workers, and admins."""

    __tablename__ = "notifications"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    complaint_id = db.Column(db.Integer, db.ForeignKey("complaints.id"), nullable=True)
    title = db.Column(db.String(140), nullable=False)
    message = db.Column(db.String(300), nullable=False)
    is_read = db.Column(db.Boolean, default=False, nullable=False, index=True)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    user = db.relationship("User", back_populates="notifications")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "complaint_id": self.complaint_id,
            "title": self.title,
            "message": self.message,
            "is_read": self.is_read,
            "created_at": self.created_at.strftime("%b %d, %Y %H:%M"),
        }
