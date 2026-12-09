import csv
import io
from collections import Counter
from typing import Dict, List

from database.models import Complaint, StreetlightPole, User
from utils.helpers import CATEGORIES, PRIORITIES, STATUSES, WARDS


def get_dashboard_metrics() -> Dict:
    complaints = Complaint.query.all()
    total = len(complaints)
    pending = sum(1 for c in complaints if c.status == "pending")
    assigned = sum(1 for c in complaints if c.status == "assigned")
    in_progress = sum(1 for c in complaints if c.status == "in_progress")
    resolved = sum(1 for c in complaints if c.status == "resolved")
    rejected = sum(1 for c in complaints if c.status == "rejected")
    critical_open = sum(
        1
        for c in complaints
        if c.priority == "critical" and c.status not in ("resolved", "rejected")
    )
    escalated_open = sum(
        1
        for c in complaints
        if c.status not in ("resolved", "rejected")
        and (c.is_escalated or c.is_sla_breached)
    )

    sla_compliant = sum(1 for c in complaints if not c.is_sla_breached)
    sla_compliance_rate = round((sla_compliant / total) * 100, 1) if total else 100.0

    resolution_hours: List[float] = []
    for c in complaints:
        if c.resolved_at and c.created_at:
            delta = (c.resolved_at - c.created_at).total_seconds() / 3600.0
            resolution_hours.append(max(delta, 0.1))

    avg_resolution_hours = (
        round(sum(resolution_hours) / len(resolution_hours), 1)
        if resolution_hours
        else 0.0
    )
    resolution_rate = round((resolved / total) * 100, 1) if total else 0.0

    ratings = [c.citizen_rating for c in complaints if c.citizen_rating is not None]
    avg_citizen_rating = round(sum(ratings) / len(ratings), 1) if ratings else 0.0

    total_workers = User.query.filter_by(role="worker", is_active_account=True).count()
    available_workers = User.query.filter_by(
        role="worker", is_active_account=True, is_available=True
    ).count()
    total_citizens = User.query.filter_by(role="citizen", is_active_account=True).count()

    poles = StreetlightPole.query.all()
    total_poles = len(poles)
    operational_poles = sum(1 for p in poles if p.status == "operational")
    faulty_poles = sum(1 for p in poles if p.status in ("faulty", "maintenance"))
    grid_uptime_pct = (
        round((operational_poles / total_poles) * 100, 1) if total_poles else 100.0
    )
    monthly_kwh_saved = round(
        sum(p.energy_kwh_saved_monthly for p in poles if p.status == "operational")
        + (resolved * 14.5),
        1,
    )
    co2_offset_kg = round(monthly_kwh_saved * 0.82, 1)

    return {
        "total": total,
        "pending": pending,
        "assigned": assigned,
        "in_progress": in_progress,
        "resolved": resolved,
        "rejected": rejected,
        "active": assigned + in_progress,
        "critical_open": critical_open,
        "escalated_open": escalated_open,
        "sla_compliance_rate": sla_compliance_rate,
        "avg_resolution_hours": avg_resolution_hours,
        "resolution_rate": resolution_rate,
        "avg_citizen_rating": avg_citizen_rating,
        "total_workers": total_workers,
        "available_workers": available_workers,
        "total_citizens": total_citizens,
        "total_poles": total_poles,
        "operational_poles": operational_poles,
        "faulty_poles": faulty_poles,
        "grid_uptime_pct": grid_uptime_pct,
        "monthly_kwh_saved": monthly_kwh_saved,
        "co2_offset_kg": co2_offset_kg,
    }


def get_analytics_payload() -> Dict:
    complaints = Complaint.query.all()
    status_counts = Counter(c.status for c in complaints)
    priority_counts = Counter(c.priority for c in complaints)
    category_counts = Counter(c.category for c in complaints)
    ward_counts = Counter(c.ward for c in complaints)

    workers = User.query.filter_by(role="worker", is_active_account=True).all()
    worker_stats = []
    for w in workers:
        w_complaints = [c for c in complaints if c.worker_id == w.id]
        w_resolved = [c for c in w_complaints if c.status == "resolved"]
        w_active = [c for c in w_complaints if c.status in ("assigned", "in_progress")]
        hours = [
            max((c.resolved_at - c.assigned_at).total_seconds() / 3600.0, 0.1)
            for c in w_resolved
            if c.resolved_at and c.assigned_at
        ]
        ratings = [c.citizen_rating for c in w_resolved if c.citizen_rating is not None]
        worker_stats.append(
            {
                "id": w.id,
                "name": w.name,
                "ward": w.ward,
                "specialization": w.specialization,
                "is_available": w.is_available,
                "total_assigned": len(w_complaints),
                "resolved_count": len(w_resolved),
                "active_count": len(w_active),
                "avg_hours": round(sum(hours) / len(hours), 1) if hours else 0.0,
                "avg_rating": round(sum(ratings) / len(ratings), 1) if ratings else None,
            }
        )

    worker_stats.sort(key=lambda item: item["resolved_count"], reverse=True)

    return {
        "metrics": get_dashboard_metrics(),
        "by_status": {s: status_counts.get(s, 0) for s in STATUSES},
        "by_priority": {p: priority_counts.get(p, 0) for p in PRIORITIES},
        "by_category": {cat: category_counts.get(cat, 0) for cat in CATEGORIES},
        "by_ward": {w: ward_counts.get(w, 0) for w in WARDS},
        "worker_stats": worker_stats,
    }


def export_complaints_csv(complaints: List[Complaint]) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(
        [
            "Ticket ID",
            "Title",
            "Category",
            "Priority",
            "Status",
            "SLA Status",
            "Ward",
            "Address",
            "Pole Number",
            "Latitude",
            "Longitude",
            "Upvotes",
            "Citizen",
            "Assigned Worker",
            "Parts Replaced",
            "Citizen Rating",
            "Created At",
            "Resolved At",
        ]
    )
    for c in complaints:
        writer.writerow(
            [
                c.ticket_id,
                c.title,
                c.category,
                c.priority,
                c.status,
                c.sla_status_label,
                c.ward,
                c.address,
                c.pole_number or "",
                c.latitude if c.latitude is not None else "",
                c.longitude if c.longitude is not None else "",
                c.upvotes,
                c.citizen.name if c.citizen else "",
                c.worker.name if c.worker else "Unassigned",
                c.parts_replaced or "",
                c.citizen_rating if c.citizen_rating is not None else "",
                c.created_at.strftime("%Y-%m-%d %H:%M") if c.created_at else "",
                c.resolved_at.strftime("%Y-%m-%d %H:%M") if c.resolved_at else "",
            ]
        )
    return buffer.getvalue()
