"""
Unit tests for FastAPI Mock Server endpoints.
Complies with Section 23 of requirements.
Uses context-managed TestClient(app) to guarantee clean lifespan/thread teardown.
"""

import unittest
from fastapi.testclient import TestClient
from api.mock_api import app, init_cache


class TestMockAPI(unittest.TestCase):

    def test_health_check(self):
        with TestClient(app) as client:
            res = client.get("/health")
            self.assertEqual(res.status_code, 200)
            self.assertEqual(res.json().get("status"), "healthy")

    def test_shopee_endpoint(self):
        with TestClient(app) as client:
            res = client.get("/api/shopee")
            self.assertEqual(res.status_code, 200)
            data = res.json()
            self.assertEqual(data.get("platform"), "Shopee")
            self.assertGreater(data.get("count", 0), 0)
            self.assertTrue(len(data.get("data", [])) > 0)
            # Check first item schema
            item = data["data"][0]
            self.assertIn("product_id", item)
            self.assertIn("revenue", item)
            self.assertIn("commission", item)

    def test_lazada_endpoint(self):
        with TestClient(app) as client:
            res = client.get("/api/lazada")
            self.assertEqual(res.status_code, 200)
            data = res.json()
            self.assertEqual(data.get("platform"), "Lazada")
            self.assertGreater(data.get("count", 0), 0)

    def test_tiktok_endpoint(self):
        with TestClient(app) as client:
            res = client.get("/api/tiktok-shop")
            self.assertEqual(res.status_code, 200)
            data = res.json()
            self.assertIn("TikTok", data.get("platform", ""))
            self.assertGreater(data.get("count", 0), 0)

    def test_simulate_refresh_endpoint(self):
        try:
            with TestClient(app) as client:
                res = client.post("/api/refresh")
                self.assertEqual(res.status_code, 200)
                data = res.json()
                self.assertEqual(data.get("status"), "success")
                self.assertIn("factor", data.get("message", ""))
        finally:
            # Khôi phục cache mẫu để không làm nhiễu các test khác
            init_cache()


if __name__ == "__main__":
    unittest.main()
