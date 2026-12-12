"""
Unit tests for AccessTrade Live API Connector and FastAPI live endpoints.
Uses unittest.mock so all tests run 100% offline, deterministically, and fast.
"""

import unittest
from unittest.mock import patch, MagicMock
import requests
from fastapi.testclient import TestClient

from api.mock_api import app
from services.connectors.accesstrade_connector import (
    AccessTradeConnector,
    transactions_to_dataframe,
    clear_fallback_cache,
)


def _mock_response(status_code: int = 200, json_data=None):
    resp = MagicMock()
    resp.status_code = status_code
    resp.json.return_value = json_data if json_data is not None else {}
    return resp


class TestAccessTradeConnector(unittest.TestCase):

    def setUp(self):
        clear_fallback_cache()

    def tearDown(self):
        clear_fallback_cache()

    @patch("services.connectors.accesstrade_connector.requests.get")
    def test_live_200_campaigns_and_empty_transactions_new_account(self, mock_get):
        campaigns_payload = {
            "data": [
                {
                    "id": "camp_shopee_vn",
                    "name": "Shopee Vietnam CPS",
                    "merchant": "Shopee",
                    "category": "E-commerce",
                    "max_com": 9.5,
                    "status": 1,
                    "start_time": "2026-01-01T00:00:00Z",
                    "end_time": "2026-12-31T23:59:59Z",
                },
                {
                    "id": "camp_tiki_vn",
                    "name": "Tiki CPS",
                    "merchant": "Tiki",
                    "category": "E-commerce",
                    "commission_policies": [{"result_value": 5.5, "reward_type": "1"}],
                    "status": "active",
                    "start_time": "2026-02-01T00:00:00Z",
                },
            ]
        }
        empty_tx_payload = {"data": [], "total": 0}

        def fake_get(url, headers=None, params=None, timeout=None):
            self.assertEqual(headers.get("Authorization"), "Token dummy_test_key")
            self.assertEqual(timeout, 10)
            if "/campaigns" in url:
                return _mock_response(200, campaigns_payload)
            if "/transactions" in url:
                self.assertIn("since", params)
                self.assertIn("until", params)
                return _mock_response(200, empty_tx_payload)
            return _mock_response(404, {})

        mock_get.side_effect = fake_get

        connector = AccessTradeConnector(api_key="dummy_test_key")
        status = connector.get_live_status(days=90)

        self.assertTrue(status["connected"])
        self.assertEqual(status["http_status"], 200)
        self.assertEqual(status["campaigns_count"], 2)
        self.assertEqual(status["transactions_count"], 0)
        self.assertIn(
            "Kết nối AccessTrade API thành công (HTTP 200) — Tài khoản mới chưa phát sinh đơn hàng",
            status["message"],
        )
        self.assertEqual(status["campaigns"][0]["campaign_name"], "Shopee Vietnam CPS")
        self.assertEqual(status["campaigns"][0]["commission"], "9.5%")
        self.assertEqual(status["campaigns"][1]["commission"], "5.5%")

    @patch("services.connectors.accesstrade_connector.requests.get")
    def test_live_200_with_transactions_normalizes_to_dataframe(self, mock_get):
        tx_payload = {
            "data": [
                {
                    "id": "TX_1001",
                    "product_id": "SKU_01",
                    "product_name": "Tai nghe chống ồn",
                    "merchant": "Shopee",
                    "product_category": "Electronics",
                    "billing": 500000,
                    "pub_commission": 45000,
                    "quantity": 1,
                    "sales_time": "2026-11-15T10:00:00Z",
                }
            ]
        }
        mock_get.return_value = _mock_response(200, tx_payload)

        connector = AccessTradeConnector(api_key="dummy_test_key")
        tx_res = connector.fetch_transactions(days=90)
        self.assertTrue(tx_res["connected"])
        self.assertEqual(tx_res["count"], 1)

        df = transactions_to_dataframe(tx_res["data"])
        self.assertEqual(len(df), 1)
        self.assertEqual(df.iloc[0]["platform"], "Shopee")
        self.assertEqual(df.iloc[0]["revenue"], 500000)
        self.assertEqual(df.iloc[0]["commission"], 45000)
        self.assertEqual(df.iloc[0]["month"], "2026-11")

    @patch("services.connectors.accesstrade_connector.requests.get")
    def test_timeout_and_network_error_fallback_cache(self, mock_get):
        # 1. Timeout when cache is empty -> graceful offline dict, no exception
        mock_get.side_effect = requests.Timeout("timed out")
        connector = AccessTradeConnector(api_key="dummy_test_key")
        res_empty = connector.fetch_campaigns()
        self.assertFalse(res_empty["connected"])
        self.assertFalse(res_empty["from_cache"])
        self.assertEqual(res_empty["count"], 0)
        self.assertIn("Quá thời gian chờ", res_empty["message"])

        # 2. Populate cache with 200 OK
        mock_get.side_effect = None
        mock_get.return_value = _mock_response(
            200,
            {"data": [{"id": "c1", "name": "Lazada CPS", "merchant": "Lazada", "max_com": 8}]},
        )
        res_ok = connector.fetch_campaigns()
        self.assertTrue(res_ok["connected"])
        self.assertEqual(res_ok["count"], 1)

        # 3. Subsequent ConnectionError -> serves Fallback Cache safely
        mock_get.side_effect = requests.ConnectionError("offline")
        res_cached = connector.fetch_campaigns()
        self.assertFalse(res_cached["connected"])
        self.assertTrue(res_cached["from_cache"])
        self.assertEqual(res_cached["count"], 1)
        self.assertEqual(res_cached["data"][0]["campaign_name"], "Lazada CPS")

    @patch("services.connectors.accesstrade_connector.get_accesstrade_api_key", return_value="dummy_test_key")
    @patch("services.connectors.accesstrade_connector.requests.get")
    def test_fastapi_live_endpoints(self, mock_get, _mock_key):
        def fake_get(url, headers=None, params=None, timeout=None):
            if "/campaigns" in url:
                return _mock_response(200, {"data": [{"id": "c1", "name": "Shopee CPS", "merchant": "Shopee", "max_com": 7}]})
            if "/transactions" in url:
                return _mock_response(200, {"data": []})
            return _mock_response(404, {})

        mock_get.side_effect = fake_get

        with TestClient(app) as client:
            r_status = client.get("/api/live/accesstrade/status")
            self.assertEqual(r_status.status_code, 200)
            s_data = r_status.json()
            self.assertTrue(s_data["connected"])
            self.assertEqual(s_data["campaigns_count"], 1)
            self.assertEqual(s_data["transactions_count"], 0)

            r_camps = client.get("/api/live/accesstrade/campaigns")
            self.assertEqual(r_camps.status_code, 200)
            self.assertEqual(r_camps.json()["count"], 1)

            r_tx = client.get("/api/live/accesstrade/transactions")
            self.assertEqual(r_tx.status_code, 200)
            t_data = r_tx.json()
            self.assertEqual(t_data["count"], 0)
            self.assertEqual(len(t_data["campaigns"]), 1)


if __name__ == "__main__":
    unittest.main()
