import io
import unittest

from PIL import Image

from app import create_app, seed_initial_data
from config import TestingConfig
from database import db
from database.models import Complaint, User


class WorkerTestCase(unittest.TestCase):
    def setUp(self):
        self.app = create_app(TestingConfig)
        self.client = self.app.test_client()
        with self.app.app_context():
            db.create_all()
            seed_initial_data()
        self.client.post(
            "/worker/login",
            data={"email": "worker@nagarglow.in", "password": "worker123"},
        )

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.drop_all()

    def _repair_image(self):
        buf = io.BytesIO()
        Image.new("RGB", (64, 64), (22, 163, 74)).save(buf, format="PNG")
        buf.seek(0)
        return (buf, "repaired.png")

    def test_worker_dashboard_and_availability_toggle(self):
        res = self.client.get("/worker/dashboard")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Vikram Singh", res.data)

        toggle_res = self.client.post("/worker/availability", follow_redirects=True)
        self.assertEqual(toggle_res.status_code, 200)
        with self.app.app_context():
            worker = User.query.filter_by(email="worker@nagarglow.in").first()
            self.assertFalse(worker.is_available)

    def test_worker_updates_task_to_resolved_with_proof(self):
        with self.app.app_context():
            task = Complaint.query.filter_by(ticket_id="NG-2026-0001").first()
            task_id = task.id

        res = self.client.post(
            f"/worker/tasks/{task_id}/update",
            data={
                "status": "resolved",
                "parts_replaced": "90W LED Driver Module",
                "note": "Replaced faulty LED module.",
                "resolution_notes": "LED head replaced and tested for 15 minutes.",
                "repair_photo": self._repair_image(),
            },
            content_type="multipart/form-data",
            follow_redirects=True,
        )
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Completed Repairs", res.data)
        self.assertIn(b"NG-2026-0001", res.data)

        with self.app.app_context():
            from database.models import StreetlightPole
            updated = db.session.get(Complaint, task_id)
            self.assertEqual(updated.status, "resolved")
            self.assertEqual(updated.parts_replaced, "90W LED Driver Module")
            self.assertIsNotNone(updated.repair_image_path)
            pole = StreetlightPole.query.filter_by(pole_code="GP-104").first()
            self.assertEqual(pole.status, "operational")

    def test_worker_cannot_access_unassigned_task(self):
        with self.app.app_context():
            other_task = Complaint.query.filter_by(ticket_id="NG-2026-0002").first()
            other_id = other_task.id

        res = self.client.get(f"/worker/tasks/{other_id}")
        self.assertEqual(res.status_code, 403)


if __name__ == "__main__":
    unittest.main()
