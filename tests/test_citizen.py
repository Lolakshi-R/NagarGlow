import io
import unittest

from PIL import Image

from app import create_app, seed_initial_data
from config import TestingConfig
from database import db
from database.models import Complaint


class CitizenTestCase(unittest.TestCase):
    def setUp(self):
        self.app = create_app(TestingConfig)
        self.client = self.app.test_client()
        with self.app.app_context():
            db.create_all()
            seed_initial_data()
        self.client.post(
            "/login",
            data={"email": "citizen@nagarglow.in", "password": "citizen123"},
        )

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.drop_all()

    def _dummy_image(self):
        buf = io.BytesIO()
        Image.new("RGB", (64, 64), (245, 158, 11)).save(buf, format="PNG")
        buf.seek(0)
        return (buf, "pole.png")

    def test_citizen_dashboard_and_complaints_list(self):
        res = self.client.get("/citizen/dashboard")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Priya Sharma", res.data)

        list_res = self.client.get("/citizen/complaints")
        self.assertEqual(list_res.status_code, 200)
        self.assertIn(b"NG-2026-0001", list_res.data)

    def test_report_complaint_with_photo_and_gps(self):
        res = self.client.post(
            "/citizen/report",
            data={
                "title": "Broken Lamp at Park Entrance",
                "category": "Streetlight Outage",
                "priority": "high",
                "ward": "Ward 2 - Green Park",
                "pole_number": "GP-309",
                "address": "Green Park North Gate",
                "description": "Lamp head is unlit since yesterday evening.",
                "latitude": "28.560100",
                "longitude": "77.207200",
                "photo": self._dummy_image(),
            },
            content_type="multipart/form-data",
            follow_redirects=True,
        )
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Broken Lamp at Park Entrance", res.data)

        with self.app.app_context():
            created = Complaint.query.filter_by(pole_number="GP-309").first()
            self.assertIsNotNone(created)
            self.assertIsNotNone(created.image_path)

    def test_track_complaint_and_profile_update(self):
        track_res = self.client.post(
            "/citizen/track",
            data={"ticket_id": "NG-2026-0001"},
            follow_redirects=True,
        )
        self.assertEqual(track_res.status_code, 200)
        self.assertIn(b"Main Gate Streetlight Completely Off", track_res.data)

        prof_res = self.client.post(
            "/citizen/profile",
            data={
                "name": "Priya S.",
                "phone": "+91 98100 99999",
                "ward": "Ward 2 - Green Park",
                "address": "44 Green Park",
            },
            follow_redirects=True,
        )
        self.assertEqual(prof_res.status_code, 200)
        self.assertIn(b"Profile updated successfully", prof_res.data)

    def test_citizen_cannot_open_another_citizens_complaint_details(self):
        with self.app.app_context():
            other = Complaint.query.filter_by(ticket_id="NG-2026-0003").first()
            other_id = other.id
        res = self.client.get(f"/citizen/complaints/{other_id}")
        self.assertEqual(res.status_code, 403)

    def test_public_track_and_confirm_and_rate_resolved_ticket(self):
        pub_res = self.client.post(
            "/track",
            data={"ticket_id": "NG-2026-0002"},
            follow_redirects=True,
        )
        self.assertEqual(pub_res.status_code, 200)
        self.assertIn(b"Flickering LED Lamp Near School Crossing", pub_res.data)

        with self.app.app_context():
            open_comp = Complaint.query.filter_by(ticket_id="NG-2026-0001").first()
            open_id = open_comp.id
            resolved_comp = Complaint.query.filter_by(ticket_id="NG-2026-0002").first()
            resolved_id = resolved_comp.id

        confirm_res = self.client.post(
            f"/citizen/complaints/{open_id}/confirm",
            follow_redirects=True,
        )
        self.assertEqual(confirm_res.status_code, 200)
        with self.app.app_context():
            refreshed = db.session.get(Complaint, open_id)
            self.assertEqual(refreshed.upvotes, 5)

        rate_res = self.client.post(
            f"/citizen/complaints/{resolved_id}/rate",
            data={"rating": "5", "feedback": "Bright and uniform light."},
            follow_redirects=True,
        )
        self.assertEqual(rate_res.status_code, 200)
        self.assertIn(b"5 / 5", rate_res.data)


if __name__ == "__main__":
    unittest.main()
