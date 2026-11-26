import os
import sys
import tempfile
import unittest
from pathlib import Path

# Use an isolated temporary DB for tests
TEST_DATA_DIR = tempfile.mkdtemp(prefix="rythusetu_test_")
os.environ["DATA_DIR"] = TEST_DATA_DIR

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from fastapi.testclient import TestClient  # noqa: E402
from backend.main import app  # noqa: E402


class TestRythuSetuAPI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    def test_health(self):
        res = self.client.get("/api/health")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["status"], "ok")

    def test_list_mandis_and_filter(self):
        res = self.client.get("/api/mandis?crop=Tomato")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertGreaterEqual(data["count"], 2)
        for item in data["items"]:
            self.assertEqual(item["crop"], "Tomato")

    def test_list_cold_storages(self):
        res = self.client.get("/api/cold-storages?district=Guntur")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertGreaterEqual(data["count"], 2)

    def test_smart_matcher(self):
        res = self.client.post(
            "/api/match",
            json={
                "crop": "Tomato",
                "quantity_tons": 5,
                "origin_hub": "Madanapalle",
                "hold_days": 14,
            },
        )
        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertIn(body["recommendation"], ("STORE_AND_HOLD", "SELL_TODAY"))
        self.assertIn("best_mandi", body)
        self.assertIn("best_storage", body)

    def test_booking_lifecycle(self):
        create_res = self.client.post(
            "/api/bookings",
            json={
                "storage_id": "cs-sairam-madanapalle",
                "farmer_name": "Srinivasulu Reddy",
                "phone": "9848012345",
                "crop": "Tomato",
                "quantity_tons": 5,
                "days": 14,
            },
        )
        self.assertEqual(create_res.status_code, 201)
        booking = create_res.json()
        self.assertTrue(booking["id"].startswith("RS-"))

        list_res = self.client.get("/api/bookings")
        self.assertEqual(list_res.status_code, 200)
        self.assertTrue(any(b["id"] == booking["id"] for b in list_res.json()["items"]))

        del_res = self.client.delete(f"/api/bookings/{booking['id']}")
        self.assertEqual(del_res.status_code, 200)

    def test_alert_lifecycle(self):
        create_res = self.client.post(
            "/api/alerts",
            json={
                "crop": "Tomato",
                "district": "Annamayya",
                "target_price_quintal": 2000,
                "phone": "9848012345",
            },
        )
        self.assertEqual(create_res.status_code, 201)
        alert = create_res.json()
        self.assertTrue(alert["id"].startswith("ALT-"))

        del_res = self.client.delete(f"/api/alerts/{alert['id']}")
        self.assertEqual(del_res.status_code, 200)


if __name__ == "__main__":
    unittest.main()
