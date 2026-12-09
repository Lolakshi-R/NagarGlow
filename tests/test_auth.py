import unittest

from app import create_app, seed_initial_data
from config import TestingConfig
from database import db
from database.models import User


class AuthTestCase(unittest.TestCase):
    def setUp(self):
        self.app = create_app(TestingConfig)
        self.client = self.app.test_client()
        with self.app.app_context():
            db.create_all()
            seed_initial_data()

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.drop_all()

    def test_landing_page_loads(self):
        res = self.client.get("/")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Nagar", res.data)

    def test_citizen_registration_and_login(self):
        res = self.client.post(
            "/register",
            data={
                "name": "Meera Joshi",
                "email": "meera@example.com",
                "phone": "9998887776",
                "ward": "Ward 1 - Central Market",
                "address": "12 Market Lane",
                "password": "password123",
                "confirm_password": "password123",
            },
            follow_redirects=True,
        )
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Welcome, Meera Joshi", res.data)

        self.client.get("/logout", follow_redirects=True)
        login_res = self.client.post(
            "/login",
            data={"email": "meera@example.com", "password": "password123"},
            follow_redirects=True,
        )
        self.assertEqual(login_res.status_code, 200)
        self.assertIn(b"Welcome, Meera Joshi", login_res.data)

    def test_admin_and_worker_portal_login(self):
        res_admin = self.client.post(
            "/admin/login",
            data={"email": "admin@nagarglow.in", "password": "admin123"},
            follow_redirects=True,
        )
        self.assertEqual(res_admin.status_code, 200)
        self.assertIn(b"Municipal Command Center", res_admin.data)
        self.client.get("/logout")

        res_worker = self.client.post(
            "/worker/login",
            data={"email": "worker@nagarglow.in", "password": "worker123"},
            follow_redirects=True,
        )
        self.assertEqual(res_worker.status_code, 200)
        self.assertIn(b"Field Portal", res_worker.data)

    def test_invalid_login_rejected(self):
        res = self.client.post(
            "/login",
            data={"email": "citizen@nagarglow.in", "password": "wrongpassword"},
            follow_redirects=True,
        )
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Invalid email or password", res.data)

    def test_notifications_api_requires_login(self):
        res = self.client.get("/api/notifications")
        self.assertEqual(res.status_code, 302)

        self.client.post(
            "/login",
            data={"email": "citizen@nagarglow.in", "password": "citizen123"},
        )
        res_auth = self.client.get("/api/notifications")
        self.assertEqual(res_auth.status_code, 200)
        self.assertIn("notifications", res_auth.get_json())


if __name__ == "__main__":
    unittest.main()
