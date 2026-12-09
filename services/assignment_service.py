from typing import Dict, List, Optional

from database import db
from database.models import Complaint, ComplaintTimeline, User, utcnow
from services.notification_service import create_notification
from utils.gps import haversine_km


def get_worker_active_load(worker_id: int) -> int:
    return Complaint.query.filter(
        Complaint.worker_id == worker_id,
        Complaint.status.in_(["assigned", "in_progress"]),
    ).count()


def get_ranked_workers_for_complaint(complaint: Complaint) -> List[Dict]:
    """Rank active field workers by availability, ward match, GPS distance, and workload."""
    workers = User.query.filter_by(role="worker", is_active_account=True).all()
    ranked = []

    for worker in workers:
        active_load = get_worker_active_load(worker.id)
        distance_km: Optional[float] = None
        if (
            complaint.latitude is not None
            and complaint.longitude is not None
            and worker.latitude is not None
            and worker.longitude is not None
        ):
            distance_km = haversine_km(
                complaint.latitude,
                complaint.longitude,
                worker.latitude,
                worker.longitude,
            )

        ward_match = bool(worker.ward and complaint.ward and worker.ward == complaint.ward)
        score = (
            (0 if worker.is_available else 100)
            + (0 if ward_match else 10)
            + active_load * 5
            + (distance_km if distance_km is not None else 15.0)
        )

        ranked.append(
            {
                "worker": worker,
                "active_load": active_load,
                "distance_km": distance_km,
                "ward_match": ward_match,
                "score": round(score, 2),
            }
        )

    ranked.sort(key=lambda item: item["score"])
    return ranked


def assign_worker_to_complaint(
    complaint: Complaint,
    worker: User,
    assigned_by_id: int,
    note: Optional[str] = None,
) -> Complaint:
    now = utcnow()
    complaint.worker_id = worker.id
    complaint.status = "assigned"
    complaint.assigned_at = now
    complaint.updated_at = now

    entry_note = (note or "").strip() or (
        f"Assigned to field technician {worker.name} ({worker.specialization or 'General Lighting'})."
    )

    db.session.add(
        ComplaintTimeline(
            complaint_id=complaint.id,
            updated_by_id=assigned_by_id,
            status="assigned",
            note=entry_note,
        )
    )

    create_notification(
        user_id=worker.id,
        title=f"New Task Assigned: {complaint.ticket_id}",
        message=f"{complaint.title} at {complaint.address} ({complaint.priority.upper()} priority).",
        complaint_id=complaint.id,
    )
    create_notification(
        user_id=complaint.citizen_id,
        title=f"{complaint.ticket_id} Technician Assigned",
        message=f"{worker.name} has been assigned to resolve your complaint.",
        complaint_id=complaint.id,
    )

    db.session.commit()
    return complaint


def auto_assign_complaint(complaint: Complaint, assigned_by_id: int) -> Optional[User]:
    ranked = get_ranked_workers_for_complaint(complaint)
    available = [r for r in ranked if r["worker"].is_available]
    target = available[0]["worker"] if available else (ranked[0]["worker"] if ranked else None)
    if not target:
        return None
    assign_worker_to_complaint(
        complaint,
        target,
        assigned_by_id=assigned_by_id,
        note=f"Auto-assigned to optimal technician {target.name}.",
    )
    return target
