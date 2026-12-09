from datetime import datetime, timezone
from typing import Optional

WARDS = [
    "Ward 1 - Central Market",
    "Ward 2 - Green Park",
    "Ward 3 - Station Road",
    "Ward 4 - Industrial Estate",
    "Ward 5 - Lakeview Colony",
    "Ward 6 - Old Town",
]

CATEGORIES = [
    "Streetlight Outage",
    "Flickering Light",
    "Damaged Pole",
    "Exposed Wiring",
    "Daytime Burning",
    "Smart Sensor Fault",
    "Low Brightness",
]

PRIORITIES = ["low", "medium", "high", "critical"]

STATUSES = ["pending", "assigned", "in_progress", "resolved", "rejected"]

POLE_STATUSES = ["operational", "faulty", "maintenance"]

LAMP_TYPES = [
    "Smart LED 90W",
    "Smart LED 120W",
    "Solar Hybrid LED 60W",
    "High Mast LED 150W",
]

SPECIALIZATIONS = [
    "General Lighting",
    "LED Fixtures",
    "Pole & Wiring",
    "Smart Sensors",
    "High Mast Lighting",
]

SLA_HOURS_BY_PRIORITY = {
    "critical": 4,
    "high": 12,
    "medium": 24,
    "low": 48,
}


def generate_ticket_id(sequence_num: int) -> str:
    year = datetime.now(timezone.utc).year
    return f"NG-{year}-{sequence_num:04d}"


def status_badge_class(status: str) -> str:
    mapping = {
        "pending": "badge-pending",
        "assigned": "badge-assigned",
        "in_progress": "badge-progress",
        "resolved": "badge-resolved",
        "rejected": "badge-rejected",
    }
    return mapping.get(status, "badge-pending")


def priority_badge_class(priority: str) -> str:
    mapping = {
        "low": "priority-low",
        "medium": "priority-medium",
        "high": "priority-high",
        "critical": "priority-critical",
    }
    return mapping.get(priority, "priority-medium")


def format_datetime(dt: Optional[datetime], fmt: str = "%b %d, %Y %I:%M %p") -> str:
    if not dt:
        return "—"
    return dt.strftime(fmt)
