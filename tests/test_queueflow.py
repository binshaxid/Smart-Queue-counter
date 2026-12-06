import unittest
import json
from app import create_app
from config import Config
from models import db, Admin, Customer, ServiceCategory, ServiceCounter, Token, QueueHistory
from services.queue_service import QueueService

class TestConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    WTF_CSRF_ENABLED = False
    SECRET_KEY = "test-secret-key"

class QueueFlowTestCase(unittest.TestCase):
    def setUp(self):
        self.app = create_app(TestConfig)
        self.client = self.app.test_client()
        self.ctx = self.app.app_context()
        self.ctx.push()
        db.create_all()

        # Seed initial admin
        self.admin = Admin(username="admin", full_name="Admin Tester")
        self.admin.set_password("admin123")
        db.session.add(self.admin)

        # Seed categories
        self.cat1 = ServiceCategory(category_code="GEN", category_name="General Enquiry", avg_service_time_mins=4, is_active=True)
        self.cat2 = ServiceCategory(category_code="FEE", category_name="Fee Payment", avg_service_time_mins=6, is_active=True)
        db.session.add_all([self.cat1, self.cat2])
        db.session.commit()

        # Seed counter
        self.counter1 = ServiceCounter(counter_name="Counter 1 - General Help", service_category_id=self.cat1.id, is_active=True)
        db.session.add(self.counter1)
        db.session.commit()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.ctx.pop()

    def login_admin(self):
        return self.client.post("/admin/login", json={"username": "admin", "password": "admin123"})

    def test_01_customer_token_generation(self):
        """Test customer token generation with validation and sequential numbering."""
        # 1. Test empty customer name
        res = self.client.post("/api/customer/generate", json={"name": "", "category_id": self.cat1.id})
        self.assertEqual(res.status_code, 400)

        # 2. Test valid generation
        res = self.client.post("/api/customer/generate", json={"name": "Alice Smith", "category_id": self.cat1.id})
        self.assertEqual(res.status_code, 201)
        data = res.get_json()
        self.assertTrue(data["success"])
        self.assertEqual(data["token"]["token_number"], "Q001")
        self.assertEqual(data["token"]["status"], "waiting")
        self.assertEqual(data["token"]["position"], 1)

        # 3. Test second sequential token
        res2 = self.client.post("/api/customer/generate", json={"name": "Bob Jones", "category_id": self.cat1.id})
        self.assertEqual(res2.status_code, 201)
        data2 = res2.get_json()
        self.assertEqual(data2["token"]["token_number"], "Q002")
        self.assertEqual(data2["token"]["position"], 2)

    def test_02_token_status_tracking(self):
        """Test customer tracking of their active token by token number."""
        gen_res = self.client.post("/api/customer/generate", json={"name": "Charlie Day", "category_id": self.cat1.id})
        token_num = gen_res.get_json()["token"]["token_number"]

        status_res = self.client.get(f"/api/customer/status/{token_num}")
        self.assertEqual(status_res.status_code, 200)
        s_data = status_res.get_json()
        self.assertTrue(s_data["success"])
        self.assertEqual(s_data["token"]["token_number"], token_num)
        self.assertEqual(s_data["token"]["customer_name"], "Charlie Day")

    def test_03_admin_authentication(self):
        """Test secure admin login and protected route enforcement."""
        # Unauthenticated access to admin stats should be 302 or 401
        res = self.client.get("/api/admin/stats")
        self.assertIn(res.status_code, [302, 401])

        # Valid login
        login_res = self.login_admin()
        self.assertEqual(login_res.status_code, 200)

        # Authenticated access
        stats_res = self.client.get("/api/admin/stats")
        self.assertEqual(stats_res.status_code, 200)

    def test_04_full_queue_lifecycle(self):
        """Test complete token workflow: Generate -> Call Next -> Recall -> Complete."""
        self.login_admin()

        # Step 1: Customer generates token
        gen_res = self.client.post("/api/customer/generate", json={"name": "David Miller", "category_id": self.cat1.id})
        token_id = gen_res.get_json()["token"]["id"]
        token_num = gen_res.get_json()["token"]["token_number"]

        # Step 2: Admin calls token
        call_res = self.client.post("/api/queue/call-next", json={"counter_id": self.counter1.id})
        self.assertEqual(call_res.status_code, 200)
        call_data = call_res.get_json()
        self.assertEqual(call_data["token"]["token_number"], token_num)
        self.assertEqual(call_data["token"]["status"], "serving")

        # Step 3: Admin recalls token
        recall_res = self.client.post("/api/queue/recall", json={"token_id": token_id})
        self.assertEqual(recall_res.status_code, 200)

        # Step 4: Admin completes token
        comp_res = self.client.post("/api/queue/complete", json={"token_id": token_id})
        self.assertEqual(comp_res.status_code, 200)
        comp_data = comp_res.get_json()
        self.assertEqual(comp_data["token"]["status"], "completed")

        # Step 5: Check public display reflects completion
        display_res = self.client.get("/api/queue/public-display")
        self.assertEqual(display_res.status_code, 200)
        d_data = display_res.get_json()["data"]
        self.assertEqual(d_data["waiting_count"], 0)
        self.assertTrue(any(t["token_number"] == token_num for t in d_data["recently_completed"]))

    def test_05_skip_and_cancel_token(self):
        """Test skipping and cancelling tokens."""
        self.login_admin()

        # Token 1 to skip
        t1 = self.client.post("/api/customer/generate", json={"name": "Emma Watson", "category_id": self.cat1.id}).get_json()["token"]
        self.client.post("/api/queue/call-next", json={"counter_id": self.counter1.id})
        skip_res = self.client.post("/api/queue/skip", json={"token_id": t1["id"]})
        self.assertEqual(skip_res.status_code, 200)
        self.assertEqual(skip_res.get_json()["token"]["status"], "skipped")

        # Token 2 to cancel
        t2 = self.client.post("/api/customer/generate", json={"name": "Frank Castle", "category_id": self.cat1.id}).get_json()["token"]
        cancel_res = self.client.post("/api/queue/cancel", json={"token_id": t2["id"]})
        self.assertEqual(cancel_res.status_code, 200)
        self.assertEqual(cancel_res.get_json()["token"]["status"], "cancelled")

    def test_06_reset_queue(self):
        """Test resetting active queue clears all waiting/serving tokens."""
        self.login_admin()
        self.client.post("/api/customer/generate", json={"name": "George", "category_id": self.cat1.id})
        self.client.post("/api/customer/generate", json={"name": "Hannah", "category_id": self.cat1.id})

        reset_res = self.client.post("/api/queue/reset")
        self.assertEqual(reset_res.status_code, 200)

        # Waiting count should now be 0
        display_res = self.client.get("/api/queue/public-display")
        self.assertEqual(display_res.get_json()["data"]["waiting_count"], 0)

if __name__ == "__main__":
    unittest.main()

