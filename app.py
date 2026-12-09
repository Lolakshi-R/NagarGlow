import os
from datetime import timedelta
from flask import Flask, flash, render_template, request
from flask_login import current_user

from config import Config
from database import db, login_manager
from database.models import (
    Complaint,
    ComplaintTimeline,
    Notification,
    SLA_HOURS_MAP,
    StreetlightPole,
    User,
    utcnow,
)
from routes import register_blueprints
from services.analytics_service import get_dashboard_metrics
from services.complaint_service import get_complaint_by_ticket
from services.notification_service import get_unread_count
from utils.helpers import (
    format_datetime,
    priority_badge_class,
    status_badge_class,
)


def seed_initial_data() -> None:
    """Populate demo users, smart poles, complaints, timeline entries, and notifications."""
    if User.query.first() is not None:
        return

    admin = User(
        name="Aarav Mehta",
        email="admin@nagarglow.in",
        phone="+91 98100 11001",
        role="admin",
        ward="Ward 1 - Central Market",
        specialization="Municipal Control",
        is_available=True,
    )
    admin.set_password("admin123")

    citizen1 = User(
        name="Priya Sharma",
        email="citizen@nagarglow.in",
        phone="+91 98100 22001",
        role="citizen",
        ward="Ward 2 - Green Park",
        address="42, Green Park Extension",
    )
    citizen1.set_password("citizen123")

    citizen2 = User(
        name="Rohan Verma",
        email="rohan@nagarglow.in",
        phone="+91 98100 22002",
        role="citizen",
        ward="Ward 3 - Station Road",
        address="18, Station Road",
    )
    citizen2.set_password("citizen123")

    worker1 = User(
        name="Vikram Singh",
        email="worker@nagarglow.in",
        phone="+91 98100 33001",
        role="worker",
        ward="Ward 2 - Green Park",
        specialization="LED Fixtures",
        is_available=True,
        latitude=28.5597,
        longitude=77.2067,
    )
    worker1.set_password("worker123")

    worker2 = User(
        name="Suresh Nair",
        email="suresh@nagarglow.in",
        phone="+91 98100 33002",
        role="worker",
        ward="Ward 1 - Central Market",
        specialization="Pole & Wiring",
        is_available=True,
        latitude=28.6315,
        longitude=77.2167,
    )
    worker2.set_password("worker123")

    worker3 = User(
        name="Kavita Rao",
        email="kavita@nagarglow.in",
        phone="+91 98100 33003",
        role="worker",
        ward="Ward 5 - Lakeview Colony",
        specialization="Smart Sensors",
        is_available=False,
        latitude=28.5921,
        longitude=77.2410,
    )
    worker3.set_password("worker123")

    db.session.add_all([admin, citizen1, citizen2, worker1, worker2, worker3])
    db.session.flush()

    now = utcnow()

    poles = [
        StreetlightPole(
            pole_code="GP-104",
            ward="Ward 2 - Green Park",
            location_name="Green Park Metro Gate 2, Main Road",
            latitude=28.5599,
            longitude=77.2069,
            wattage=90,
            lamp_type="Smart LED 90W",
            controller_id="IOT-GP-104",
            status="maintenance",
            energy_kwh_saved_monthly=41.2,
            csr_partner="Municipal Smart Grid",
            last_inspected_at=now - timedelta(days=5),
        ),
        StreetlightPole(
            pole_code="CM-042",
            ward="Ward 1 - Central Market",
            location_name="Sunrise Public School Crossing, Central Market",
            latitude=28.6328,
            longitude=77.2195,
            wattage=90,
            lamp_type="Smart LED 90W",
            controller_id="IOT-CM-042",
            status="operational",
            energy_kwh_saved_monthly=44.0,
            csr_partner="Tata Power CSR Corridor",
            last_inspected_at=now - timedelta(days=1),
        ),
        StreetlightPole(
            pole_code="SR-219",
            ward="Ward 3 - Station Road",
            location_name="Platform 1 Approach, Station Road",
            latitude=28.6419,
            longitude=77.2208,
            wattage=120,
            lamp_type="High Mast LED 150W",
            controller_id="IOT-SR-219",
            status="faulty",
            energy_kwh_saved_monthly=52.5,
            csr_partner="L&T Urban Mobility",
            last_inspected_at=now - timedelta(days=12),
        ),
        StreetlightPole(
            pole_code="LV-088",
            ward="Ward 5 - Lakeview Colony",
            location_name="Lakeview Promenade, East Gate",
            latitude=28.5912,
            longitude=77.2401,
            wattage=60,
            lamp_type="Solar Hybrid LED 60W",
            controller_id="IOT-LV-088",
            status="maintenance",
            energy_kwh_saved_monthly=64.0,
            csr_partner="GreenGrid Solar CSR",
            last_inspected_at=now - timedelta(days=3),
        ),
        StreetlightPole(
            pole_code="IE-301",
            ward="Ward 4 - Industrial Estate",
            location_name="Sector 4 Logistics Avenue, Industrial Estate",
            latitude=28.5355,
            longitude=77.2610,
            wattage=120,
            lamp_type="Smart LED 120W",
            controller_id="IOT-IE-301",
            status="operational",
            energy_kwh_saved_monthly=55.8,
            csr_partner="Industrial Association PPP",
            last_inspected_at=now - timedelta(days=2),
        ),
        StreetlightPole(
            pole_code="OT-112",
            ward="Ward 6 - Old Town",
            location_name="Heritage Clock Tower Plaza, Old Town",
            latitude=28.6505,
            longitude=77.2312,
            wattage=60,
            lamp_type="Solar Hybrid LED 60W",
            controller_id="IOT-OT-112",
            status="operational",
            energy_kwh_saved_monthly=58.4,
            csr_partner="Municipal Smart Grid",
            last_inspected_at=now - timedelta(days=4),
        ),
        StreetlightPole(
            pole_code="GP-108",
            ward="Ward 2 - Green Park",
            location_name="Community Hospital Junction, Green Park",
            latitude=28.5625,
            longitude=77.2098,
            wattage=90,
            lamp_type="Smart LED 90W",
            controller_id="IOT-GP-108",
            status="operational",
            energy_kwh_saved_monthly=42.0,
            csr_partner="Tata Power CSR Corridor",
            last_inspected_at=now - timedelta(days=2),
        ),
        StreetlightPole(
            pole_code="CM-051",
            ward="Ward 1 - Central Market",
            location_name="Civic Bus Terminal Forecourt",
            latitude=28.6301,
            longitude=77.2144,
            wattage=150,
            lamp_type="High Mast LED 150W",
            controller_id="IOT-CM-051",
            status="operational",
            energy_kwh_saved_monthly=61.5,
            csr_partner="L&T Urban Mobility",
            last_inspected_at=now - timedelta(days=1),
        ),
    ]
    db.session.add_all(poles)

    sample_complaints = [
        Complaint(
            ticket_id="NG-2026-0001",
            citizen_id=citizen1.id,
            worker_id=worker1.id,
            title="Main Gate Streetlight Completely Off",
            description="Pole #GP-104 near Green Park Metro Exit 2 has been dark for two nights, creating a blind spot for pedestrians.",
            category="Streetlight Outage",
            priority="high",
            status="in_progress",
            address="Green Park Metro Gate 2, Main Road",
            ward="Ward 2 - Green Park",
            pole_number="GP-104",
            latitude=28.5599,
            longitude=77.2069,
            image_path="images/illustrations/citizen_report.png",
            upvotes=4,
            sla_hours=SLA_HOURS_MAP["high"],
            sla_due_at=now + timedelta(hours=2),
            assigned_at=now - timedelta(hours=6),
            started_at=now - timedelta(hours=2),
            created_at=now - timedelta(hours=10),
        ),
        Complaint(
            ticket_id="NG-2026-0002",
            citizen_id=citizen1.id,
            worker_id=worker2.id,
            title="Flickering LED Lamp Near School Crossing",
            description="Rapid flickering on the LED luminaire above the zebra crossing outside Sunrise Public School.",
            category="Flickering Light",
            priority="medium",
            status="resolved",
            address="Sunrise Public School Crossing, Central Market",
            ward="Ward 1 - Central Market",
            pole_number="CM-042",
            latitude=28.6328,
            longitude=77.2195,
            image_path="images/illustrations/citizen_report.png",
            repair_image_path="images/illustrations/repair_crew.png",
            resolution_notes="Replaced faulty driver module and tested dusk-to-dawn relay.",
            parts_replaced="90W Constant-Current LED Driver + Surge Protector",
            upvotes=2,
            sla_hours=SLA_HOURS_MAP["medium"],
            sla_due_at=now - timedelta(days=1, hours=3),
            citizen_rating=5,
            citizen_feedback="Restored the same evening. School crossing is bright and safe now.",
            assigned_at=now - timedelta(days=2),
            started_at=now - timedelta(days=2) + timedelta(hours=1),
            resolved_at=now - timedelta(days=1, hours=20),
            created_at=now - timedelta(days=2, hours=3),
        ),
        Complaint(
            ticket_id="NG-2026-0003",
            citizen_id=citizen2.id,
            worker_id=None,
            title="Exposed Wiring at Junction Box Base",
            description="The inspection cover on pole SR-219 is missing and live wires are exposed near the footpath.",
            category="Exposed Wiring",
            priority="critical",
            status="pending",
            address="Platform 1 Approach, Station Road",
            ward="Ward 3 - Station Road",
            pole_number="SR-219",
            latitude=28.6419,
            longitude=77.2208,
            upvotes=6,
            sla_hours=SLA_HOURS_MAP["critical"],
            sla_due_at=now + timedelta(hours=1),
            is_escalated=True,
            created_at=now - timedelta(hours=3),
        ),
        Complaint(
            ticket_id="NG-2026-0004",
            citizen_id=citizen2.id,
            worker_id=worker1.id,
            title="Daytime Burning Along Lake Promenade",
            description="Three consecutive poles stay lit throughout the afternoon due to a stuck timer sensor.",
            category="Daytime Burning",
            priority="low",
            status="assigned",
            address="Lakeview Promenade, East Gate",
            ward="Ward 5 - Lakeview Colony",
            pole_number="LV-088",
            latitude=28.5912,
            longitude=77.2401,
            upvotes=1,
            sla_hours=SLA_HOURS_MAP["low"],
            sla_due_at=now + timedelta(hours=40),
            assigned_at=now - timedelta(hours=4),
            created_at=now - timedelta(hours=8),
        ),
    ]

    db.session.add_all(sample_complaints)
    db.session.flush()

    for comp in sample_complaints:
        db.session.add(
            ComplaintTimeline(
                complaint_id=comp.id,
                updated_by_id=comp.citizen_id,
                status="pending",
                note="Complaint submitted by citizen.",
                created_at=comp.created_at,
            )
        )
        if comp.worker_id:
            db.session.add(
                ComplaintTimeline(
                    complaint_id=comp.id,
                    updated_by_id=admin.id,
                    status="assigned",
                    note="Assigned to field technician.",
                    created_at=comp.assigned_at or comp.created_at,
                )
            )
        if comp.status in ("in_progress", "resolved"):
            db.session.add(
                ComplaintTimeline(
                    complaint_id=comp.id,
                    updated_by_id=comp.worker_id,
                    status="in_progress",
                    note="Technician arrived on site and started inspection.",
                    created_at=comp.started_at or comp.created_at,
                )
            )
        if comp.status == "resolved":
            db.session.add(
                ComplaintTimeline(
                    complaint_id=comp.id,
                    updated_by_id=comp.worker_id,
                    status="resolved",
                    note=comp.resolution_notes or "Repair completed.",
                    created_at=comp.resolved_at or comp.created_at,
                )
            )

    db.session.add_all(
        [
            Notification(
                user_id=admin.id,
                complaint_id=sample_complaints[2].id,
                title="Critical Complaint NG-2026-0003",
                message="Exposed Wiring reported at Station Road requires urgent dispatch.",
            ),
            Notification(
                user_id=worker1.id,
                complaint_id=sample_complaints[0].id,
                title="Active Task NG-2026-0001",
                message="Main Gate Streetlight Completely Off is marked In Progress.",
            ),
            Notification(
                user_id=citizen1.id,
                complaint_id=sample_complaints[1].id,
                title="NG-2026-0002 Resolved",
                message="Flickering LED Lamp Near School Crossing has been repaired.",
            ),
        ]
    )
    db.session.commit()


def create_app(config_class=Config) -> Flask:
    app = Flask(__name__)
    app.config.from_object(config_class)

    os.makedirs(os.path.join(app.root_path, "database"), exist_ok=True)
    os.makedirs(app.config["COMPLAINT_UPLOAD_FOLDER"], exist_ok=True)
    os.makedirs(app.config["REPAIR_UPLOAD_FOLDER"], exist_ok=True)

    db.init_app(app)
    login_manager.init_app(app)
    register_blueprints(app)

    @app.context_processor
    def inject_globals():
        unread_count = 0
        if current_user.is_authenticated:
            unread_count = get_unread_count(current_user.id)
        return {
            "app_name": app.config.get("APP_NAME", "NagarGlow"),
            "unread_notifications_count": unread_count,
            "status_badge_class": status_badge_class,
            "priority_badge_class": priority_badge_class,
            "format_datetime": format_datetime,
        }

    @app.route("/")
    def index():
        metrics = get_dashboard_metrics()
        recent_resolved = (
            Complaint.query.filter_by(status="resolved")
            .order_by(Complaint.resolved_at.desc())
            .limit(4)
            .all()
        )
        poles = [p.to_dict() for p in StreetlightPole.query.all()]
        complaints_geo = [c.to_dict() for c in Complaint.query.all()]
        return render_template(
            "index.html",
            metrics=metrics,
            recent_resolved=recent_resolved,
            poles=poles,
            complaints_geo=complaints_geo,
        )

    @app.route("/track", methods=["GET", "POST"])
    def public_track():
        ticket_id = (
            request.form.get("ticket_id") or request.args.get("ticket_id") or ""
        ).strip()
        complaint = None
        if ticket_id:
            complaint = get_complaint_by_ticket(ticket_id)
            if not complaint:
                flash(f"No docket found with Ticket ID '{ticket_id}'.", "warning")
        sample_tickets = (
            Complaint.query.order_by(Complaint.created_at.desc()).limit(4).all()
        )
        return render_template(
            "citizen/track_complaint.html",
            complaint=complaint,
            ticket_id=ticket_id,
            searched=bool(ticket_id),
            my_recent=sample_tickets,
            is_public_view=True,
        )

    @app.errorhandler(403)
    def forbidden(error):
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def page_not_found(error):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def internal_error(error):
        db.session.rollback()
        return render_template("errors/500.html"), 500

    with app.app_context():
        db.create_all()
        if not app.config.get("TESTING"):
            seed_initial_data()

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
