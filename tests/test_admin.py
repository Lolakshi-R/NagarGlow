import unittest

from app import create_app, seed_initial_data
from config import TestingConfig
from database import db
from database.models import Complaint, User


class AdminTestCase(unittest.TestCase):
    def setUp(self):
        self.app = create_app(TestingConfig)
        self.client = self.app.test_client()
        with self.app.app_context():
            db.create_all()
            seed_initial_data()
        self.client.post(
            "/admin/login",
            data={"email": "admin@nagarglow.in", "password": "admin123"},
        )

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.drop_all()

    def test_admin_dashboard_and_live_map(self):
        res = self.client.get("/admin/dashboard")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Municipal Command Center", res.data)

        map_res = self.client.get("/admin/live-map")
        self.assertEqual(map_res.status_code, 200)

        api_res = self.client.get("/admin/api/map-data")
        self.assertEqual(api_res.status_code, 200)
        payload = api_res.get_json()
        self.assertGreaterEqual(len(payload["complaints"]), 4)
        self.assertGreaterEqual(len(payload["workers"]), 3)

    def test_add_worker_and_auto_assign(self):
        add_res = self.client.post(
            "/admin/workers/add",
            data={
                "name": "Deepak Verma",
                "email": "deepak@nagarglow.in",
                "phone": "9810011223",
                "ward": "Ward 3 - Station Road",
                "specialization": "Pole & Wiring",
                "latitude": "28.6415",
                "longitude": "77.2201",
            },
            follow_redirects=True,
        )
        self.assertEqual(add_res.status_code, 200)
        self.assertIn(b"Deepak Verma", add_res.data)

        with self.app.app_context():
            pending = Complaint.query.filter_by(ticket_id="NG-2026-0003").first()
            pending_id = pending.id

        assign_res = self.client.post(
            f"/admin/assign/{pending_id}",
            data={"auto_assign": "1"},
            follow_redirects=True,
        )
        self.assertEqual(assign_res.status_code, 200)

        with self.app.app_context():
            updated = db.session.get(Complaint, pending_id)
            self.assertEqual(updated.status, "assigned")
            self.assertIsNotNone(updated.worker_id)

    def test_analytics_and_csv_export(self):
        analytics_res = self.client.get("/admin/analytics")
        self.assertEqual(analytics_res.status_code, 200)
        self.assertIn(b"Field Technician Leaderboard", analytics_res.data)

        csv_res = self.client.get("/admin/reports/export")
        self.assertEqual(csv_res.status_code, 200)
        self.assertIn("text/csv", csv_res.content_type)
        self.assertIn(b"NG-2026-0001", csv_res.data)

    def test_non_admin_forbidden_from_admin_dashboard(self):
        self.client.get("/logout")
        self.client.post(
            "/login",
            data={"email": "citizen@nagarglow.in", "password": "citizen123"},
        )
        res = self.client.get("/admin/dashboard")
        self.assertEqual(res.status_code, 403)

    def test_smart_pole_inventory_and_auto_dispatch_all(self):
        poles_res = self.client.get("/admin/poles")
        self.assertEqual(poles_res.status_code, 200)
        self.assertIn(b"GP-104", poles_res.data)

        add_pole_res = self.client.post(
            "/admin/poles",
            data={
                "action": "add_pole",
                "pole_code": "IE-405",
                "ward": "Ward 4 - Industrial Estate",
                "location_name": "Industrial Estate North Gate",
                "lamp_type": "Smart LED 120W",
                "wattage": "120",
                "csr_partner": "Industrial PPP Grid",
                "latitude": "28.5360",
                "longitude": "77.2620",
            },
            follow_redirects=True,
        )
        self.assertEqual(add_pole_res.status_code, 200)
        self.assertIn(b"IE-405", add_pole_res.data)

        dispatch_res = self.client.post(
            "/admin/complaints/auto-dispatch-all",
            follow_redirects=True,
        )
        self.assertEqual(dispatch_res.status_code, 200)
        with self.app.app_context():
            pending_left = Complaint.query.filter_by(status="pending").count()
            self.assertEqual(pending_left, 0)


if __name__ == "__main__":
    unittest.main()
