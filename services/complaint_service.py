from datetime import timedelta
from typing import Dict, List, Optional
from sqlalchemy import or_

from database import db
from database.models import (
    Complaint,
    ComplaintTimeline,
    SLA_HOURS_MAP,
    StreetlightPole,
    utcnow,
)
from services.notification_service import create_notification, notify_admins
from utils.gps import validate_coordinates
from utils.helpers import generate_ticket_id


def _next_ticket_id() -> str:
    last = Complaint.query.order_by(Complaint.id.desc()).first()
    seq = (last.id + 1) if last else 1
    candidate = generate_ticket_id(seq)
    while Complaint.query.filter_by(ticket_id=candidate).first() is not None:
        seq += 1
        candidate = generate_ticket_id(seq)
    return candidate


def create_complaint(
    citizen_id: int,
    title: str,
    description: str,
    category: str,
    priority: str,
    address: str,
    ward: str,
    pole_number: Optional[str] = None,
    latitude: Optional[float] = None,
    longitude: Optional[float] = None,
    image_path: Optional[str] = None,
) -> Complaint:
    valid_coords, lat, lng = validate_coordinates(latitude, longitude)
    if not valid_coords:
        lat, lng = None, None

    clean_pole = pole_number.strip().upper() if pole_number and pole_number.strip() else None
    prio = priority or "medium"
    sla_hours = SLA_HOURS_MAP.get(prio, 24)
    now = utcnow()

    complaint = Complaint(
        ticket_id=_next_ticket_id(),
        citizen_id=citizen_id,
        title=title.strip(),
        description=description.strip(),
        category=category or "Streetlight Outage",
        priority=prio,
        status="pending",
        address=address.strip(),
        ward=ward or "Ward 1 - Central Market",
        pole_number=clean_pole,
        latitude=lat,
        longitude=lng,
        image_path=image_path,
        sla_hours=sla_hours,
        sla_due_at=now + timedelta(hours=sla_hours),
        created_at=now,
    )
    db.session.add(complaint)
    db.session.flush()

    if clean_pole:
        pole = StreetlightPole.query.filter_by(pole_code=clean_pole).first()
        if pole:
            pole.status = "faulty"

    timeline = ComplaintTimeline(
        complaint_id=complaint.id,
        updated_by_id=citizen_id,
        status="pending",
        note=f"Complaint submitted by citizen (SLA Target: {sla_hours}h).",
    )
    db.session.add(timeline)

    notify_admins(
        title=f"New Complaint {complaint.ticket_id}",
        message=f"{complaint.category} reported at {complaint.address} ({complaint.ward}).",
        complaint_id=complaint.id,
    )
    create_notification(
        user_id=citizen_id,
        title=f"Ticket {complaint.ticket_id} Registered",
        message="Your streetlight complaint has been received and is pending review.",
        complaint_id=complaint.id,
    )
    db.session.commit()
    return complaint


def get_complaint_by_id(complaint_id: int) -> Optional[Complaint]:
    return db.session.get(Complaint, complaint_id)


def get_complaint_by_ticket(ticket_id: str) -> Optional[Complaint]:
    if not ticket_id:
        return None
    return Complaint.query.filter_by(ticket_id=ticket_id.strip().upper()).first()


def list_complaints(
    status: Optional[str] = None,
    priority: Optional[str] = None,
    ward: Optional[str] = None,
    search: Optional[str] = None,
    citizen_id: Optional[int] = None,
    worker_id: Optional[int] = None,
) -> List[Complaint]:
    query = Complaint.query

    if citizen_id is not None:
        query = query.filter_by(citizen_id=citizen_id)
    if worker_id is not None:
        query = query.filter_by(worker_id=worker_id)
    if status and status != "all":
        query = query.filter_by(status=status)
    if priority and priority != "all":
        query = query.filter_by(priority=priority)
    if ward and ward != "all":
        query = query.filter_by(ward=ward)
    if search:
        term = f"%{search.strip()}%"
        query = query.filter(
            or_(
                Complaint.ticket_id.ilike(term),
                Complaint.title.ilike(term),
                Complaint.address.ilike(term),
                Complaint.pole_number.ilike(term),
                Complaint.category.ilike(term),
            )
        )

    return query.order_by(Complaint.created_at.desc()).all()


def update_complaint_status(
    complaint: Complaint,
    new_status: str,
    updated_by_id: int,
    note: Optional[str] = None,
    repair_image_path: Optional[str] = None,
    resolution_notes: Optional[str] = None,
    parts_replaced: Optional[str] = None,
) -> Complaint:
    now = utcnow()
    complaint.status = new_status
    complaint.updated_at = now

    if parts_replaced:
        complaint.parts_replaced = parts_replaced.strip()

    if new_status == "in_progress":
        if not complaint.started_at:
            complaint.started_at = now
        if complaint.pole_number:
            pole = StreetlightPole.query.filter_by(pole_code=complaint.pole_number).first()
            if pole:
                pole.status = "maintenance"
    elif new_status == "resolved":
        complaint.resolved_at = now
        complaint.is_escalated = False
        if repair_image_path:
            complaint.repair_image_path = repair_image_path
        if resolution_notes:
            complaint.resolution_notes = resolution_notes.strip()
        if complaint.pole_number:
            pole = StreetlightPole.query.filter_by(pole_code=complaint.pole_number).first()
            if pole:
                pole.status = "operational"
                pole.last_inspected_at = now

    if repair_image_path and not complaint.repair_image_path:
        complaint.repair_image_path = repair_image_path

    default_notes = {
        "pending": "Complaint reopened to pending.",
        "assigned": "Field technician assigned.",
        "in_progress": "Technician arrived on site and started repair.",
        "resolved": "Streetlight repair completed and verified.",
        "rejected": "Complaint closed/rejected after verification.",
    }
    entry_note = (note or "").strip() or default_notes.get(
        new_status, f"Status updated to {new_status}."
    )

    db.session.add(
        ComplaintTimeline(
            complaint_id=complaint.id,
            updated_by_id=updated_by_id,
            status=new_status,
            note=entry_note,
        )
    )

    status_label = new_status.replace("_", " ").title()
    create_notification(
        user_id=complaint.citizen_id,
        title=f"{complaint.ticket_id}: {status_label}",
        message=entry_note,
        complaint_id=complaint.id,
    )
    if new_status in ("resolved", "rejected"):
        notify_admins(
            title=f"{complaint.ticket_id} Marked {status_label}",
            message=entry_note,
            complaint_id=complaint.id,
        )

    db.session.commit()
    return complaint


def upvote_complaint(complaint: Complaint) -> Complaint:
    """Allow community members to confirm an ongoing outage and auto-escalate if widespread."""
    complaint.upvotes = (complaint.upvotes or 1) + 1
    if complaint.upvotes >= 3 and complaint.priority in ("low", "medium"):
        complaint.priority = "high"
        complaint.is_escalated = True
        db.session.add(
            ComplaintTimeline(
                complaint_id=complaint.id,
                updated_by_id=None,
                status=complaint.status,
                note=f"Priority auto-elevated to HIGH after {complaint.upvotes} citizen confirmations.",
            )
        )
    db.session.commit()
    return complaint


def submit_citizen_rating(
    complaint: Complaint, citizen_id: int, rating: int, feedback: Optional[str] = None
) -> Complaint:
    rating_clamped = max(1, min(5, int(rating)))
    complaint.citizen_rating = rating_clamped
    complaint.citizen_feedback = (feedback or "").strip() or None

    db.session.add(
        ComplaintTimeline(
            complaint_id=complaint.id,
            updated_by_id=citizen_id,
            status=complaint.status,
            note=f"Citizen verified repair with {rating_clamped}/5 rating."
            + (f" Feedback: {complaint.citizen_feedback}" if complaint.citizen_feedback else ""),
        )
    )
    if complaint.worker_id:
        create_notification(
            user_id=complaint.worker_id,
            title=f"Citizen Rating {rating_clamped}/5 on {complaint.ticket_id}",
            message=complaint.citizen_feedback or "Citizen verified your streetlight repair.",
            complaint_id=complaint.id,
        )
    db.session.commit()
    return complaint


def get_citizen_stats(citizen_id: int) -> Dict[str, int]:
    total = Complaint.query.filter_by(citizen_id=citizen_id).count()
    pending = Complaint.query.filter_by(citizen_id=citizen_id, status="pending").count()
    active = Complaint.query.filter(
        Complaint.citizen_id == citizen_id,
        Complaint.status.in_(["assigned", "in_progress"]),
    ).count()
    resolved = Complaint.query.filter_by(citizen_id=citizen_id, status="resolved").count()
    return {
        "total": total,
        "pending": pending,
        "active": active,
        "resolved": resolved,
    }
