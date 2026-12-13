"""
Offline Unit Tests for 2-Tier Hybrid Chatbot:
  - Tier 1: Local NLP & Entity Engine (10 intents, Entity Extraction, What-If, Confidence Guard)
  - Tier 3: Grounded Gemini LLM (HTTP 200 grounded response + auto-fallback on missing key/429/Timeout)
Runs 100% offline using unittest.mock.
"""

import unittest
from unittest.mock import patch, MagicMock
import pandas as pd
import requests

from ai.chatbot import AffiliateChatbotAssistant, extract_entities
from ai.llm_assistant import (
    build_verified_context,
    answer_with_hybrid_ai,
    normalize_gemini_model,
)


def _make_sample_df() -> pd.DataFrame:
    return pd.DataFrame([
        {
            "product_id": "SP01", "product_name": "Tai nghe Bluetooth Pro", "category": "Electronics",
            "price": 500000, "clicks": 2000, "orders": 100, "conversion_rate": 5.0,
            "revenue": 50_000_000, "commission": 5_000_000, "ad_cost": 1_500_000,
            "profit": 3_500_000, "roi": 3.33, "platform": "Shopee", "region": "Hanoi",
            "date": "2026-08-10", "month": "2026-08",
        },
        {
            "product_id": "SP02", "product_name": "Sạc dự phòng 20000mAh", "category": "Electronics",
            "price": 400000, "clicks": 3000, "orders": 45, "conversion_rate": 1.5,
            "revenue": 18_000_000, "commission": 1_800_000, "ad_cost": 2_000_000,
            "profit": -200_000, "roi": 0.90, "platform": "Shopee", "region": "Ho Chi Minh",
            "date": "2026-09-12", "month": "2026-09",
        },
        {
            "product_id": "LZ01", "product_name": "Nồi chiên không dầu", "category": "Home",
            "price": 1500000, "clicks": 1500, "orders": 60, "conversion_rate": 4.0,
            "revenue": 90_000_000, "commission": 9_000_000, "ad_cost": 3_000_000,
            "profit": 6_000_000, "roi": 3.00, "platform": "Lazada", "region": "Hanoi",
            "date": "2026-09-18", "month": "2026-09",
        },
        {
            "product_id": "TT01", "product_name": "Son dưỡng môi Collagen", "category": "Beauty",
            "price": 200000, "clicks": 1000, "orders": 80, "conversion_rate": 8.0,
            "revenue": 16_000_000, "commission": 2_400_000, "ad_cost": 800_000,
            "profit": 1_600_000, "roi": 3.00, "platform": "TikTok Shop", "region": "Da Nang",
            "date": "2026-10-05", "month": "2026-10",
        },
    ])


def _mock_gemini_response(status_code: int = 200, text: str = ""):
    resp = MagicMock()
    resp.status_code = status_code
    resp.json.return_value = {
        "candidates": [{"content": {"parts": [{"text": text}]}}]
    }
    return resp


class TestHybridChatbot(unittest.TestCase):

    def setUp(self):
        self.bot = AffiliateChatbotAssistant()
        self.df = _make_sample_df()

    def test_all_10_local_intents_classification_and_answers(self):
        extra = {
            "upload_summary": {
                "source_filename": "affiliate_orders_2025.xlsx",
                "total_rows": 20,
                "settled_count": 18,
                "refunded_orders_count": 2,
                "refunded_items_total": 3,
                "pending_or_other_count": 0,
                "total_gmv": 15_000_000,
                "total_commission": 1_500_000,
                "avg_settlement_days": 7.5,
            },
            "live_accesstrade": {
                "connected": True,
                "http_status": 200,
                "response_time_ms": 135.0,
                "campaigns_count": 2,
                "transactions_count": 0,
                "message": "Kết nối AccessTrade API thành công (HTTP 200) — Tài khoản mới chưa phát sinh đơn hàng",
                "campaigns": [
                    {
                        "campaign_name": "VPBank Mở thẻ tín dụng",
                        "merchant": "VPBank",
                        "category": "Ngân hàng",
                        "commission": "450,000 ₫",
                        "status": "Đang chạy",
                    },
                    {
                        "campaign_name": "Shopee Vietnam CPS",
                        "merchant": "Shopee",
                        "category": "E-commerce",
                        "commission": "9.5%",
                        "status": "Đang chạy",
                    },
                ],
            },
        }

        cases = [
            ("Tổng doanh thu và lợi nhuận hiện tại là bao nhiêu?", "overview_revenue", "Mô phỏng (6 tháng)"),
            ("Top sản phẩm bán chạy nhất?", "top_products", "Mô phỏng (6 tháng)"),
            ("So sánh Shopee và Lazada?", "platform_compare", "Mô phỏng (6 tháng)"),
            ("Dự báo doanh thu tháng tới?", "forecast", "Mô phỏng (6 tháng)"),
            ("Sản phẩm nào đang đốt tiền Ads cần tối ưu?", "campaign_optimize", "Mô phỏng (6 tháng)"),
            ("Thuế TNCN & GTGT phải nộp bao nhiêu theo luật 2026?", "tax_legal", "Mô phỏng (6 tháng)"),
            ("Nếu hoa hồng 1,2 tỷ thì thuế bao nhiêu?", "what_if", "Mô phỏng (6 tháng)"),
            ("Tỷ lệ hoàn tiền & thời gian quyết toán?", "tiktok_settlement", "Upload Dữ liệu Thật (Excel/CSV)"),
            ("Trạng thái API & top chiến dịch ngân hàng AccessTrade?", "accesstrade_campaigns", "Live API (AccessTrade)"),
            ("Bạn làm được gì?", "help_capabilities", "Mô phỏng (6 tháng)"),
        ]

        for query, expected_intent, src in cases:
            res = self.bot.answer_query(query, self.df, data_source=src, extra_context=extra)
            self.assertEqual(res["intent"], expected_intent, f"Failed intent for: {query}")
            self.assertEqual(res["engine"], "local_nlp")
            self.assertGreater(res["confidence"], 0.0)
            self.assertEqual(res["data_source"], src)
            self.assertTrue(len(res["answer"]) > 20)

        # Verify specific domain content for Tax, TikTok settlement, and AccessTrade
        tax_res = self.bot.answer_query("Thuế TNCN & GTGT phải nộp bao nhiêu?", self.df)
        self.assertIn("5%", tax_res["answer"])
        self.assertIn("1,000,000,000", tax_res["answer"])
        self.assertIn("109/2025/QH15", tax_res["answer"])

        tt_res = self.bot.answer_query(
            "Tỷ lệ hoàn tiền & thời gian quyết toán?",
            self.df,
            data_source="Upload Dữ liệu Thật (Excel/CSV)",
            extra_context=extra,
        )
        self.assertIn("18", tt_res["answer"])
        self.assertIn("7.5 ngày", tt_res["answer"])

        at_res = self.bot.answer_query(
            "Có chiến dịch ngân hàng nào trên AccessTrade không?",
            self.df,
            data_source="Live API (AccessTrade)",
            extra_context=extra,
        )
        self.assertIn("VPBank", at_res["answer"])

    def test_entity_extraction_platform_and_month_filtering(self):
        # Single platform filter: Shopee only (50M + 18M = 68,000,000 ₫)
        res_shopee = self.bot.answer_query("Doanh thu Shopee là bao nhiêu?", self.df)
        self.assertEqual(res_shopee["intent"], "overview_revenue")
        self.assertEqual(res_shopee["entities"]["platform"], "Shopee")
        self.assertIn("68,000,000 ₫", res_shopee["answer"])

        # Platform + specific month filter: Lazada in 2026-09 (Commission = 9,000,000 ₫)
        res_lz_sep = self.bot.answer_query("Hoa hồng Lazada tháng 2026-09 bao nhiêu?", self.df)
        self.assertEqual(res_lz_sep["intent"], "overview_revenue")
        self.assertEqual(res_lz_sep["entities"]["platform"], "Lazada")
        self.assertEqual(res_lz_sep["entities"]["month"], "2026-09")
        self.assertIn("9,000,000 ₫", res_lz_sep["answer"])

        # Missing month gracefully reports available months
        res_missing = self.bot.answer_query("Doanh thu tháng 2025-01 là bao nhiêu?", self.df)
        self.assertTrue(res_missing["entities"]["month_missing"])
        self.assertIn("2026-08", res_missing["answer"])
        self.assertIn("2026-10", res_missing["answer"])

    def test_what_if_tax_and_ad_cost_simulations(self):
        # 1.2 tỷ/năm -> 5% PIT (60M), 5% VAT (60M), Net 1.08B, exceeds 1B
        res_12b = self.bot.answer_query("Nếu hoa hồng 1,2 tỷ thì thuế bao nhiêu?", self.df)
        self.assertEqual(res_12b["intent"], "what_if")
        self.assertEqual(res_12b["entities"]["amount_vnd"], 1_200_000_000.0)
        self.assertIn("60,000,000 ₫", res_12b["answer"])
        self.assertIn("1,080,000,000 ₫", res_12b["answer"])
        self.assertIn("VƯỢT NGƯỠNG", res_12b["answer"])

        # 800 triệu -> does NOT exceed 1B
        res_800m = self.bot.answer_query("800 triệu có phải nộp thuế không?", self.df)
        self.assertEqual(res_800m["intent"], "what_if")
        self.assertIn("CHƯA VƯỢT NGƯỠNG", res_800m["answer"])

        # Reduce ad cost by 20% on sample df (total ads = 7,300,000 -> saves 1,460,000)
        res_ads = self.bot.answer_query(
            "Nếu giảm chi phí ads 20% thì lợi nhuận tăng bao nhiêu?", self.df
        )
        self.assertEqual(res_ads["intent"], "what_if")
        self.assertEqual(res_ads["entities"]["percent"], 20.0)
        self.assertIn("1,460,000 ₫", res_ads["answer"])

    def test_confidence_threshold_blocks_out_of_scope_query(self):
        for oos_q in [
            "Hôm nay thời tiết Hà Nội thế nào?",
            "Đội bóng nào vô địch World Cup?",
            "Cách nấu phở bò ngon tại nhà?",
        ]:
            res = self.bot.answer_query(oos_q, self.df)
            self.assertEqual(res["intent"], "out_of_scope", f"Should reject OOS query: {oos_q}")
            self.assertIn("nằm ngoài phạm vi", res["answer"])
            self.assertIn("gợi ý", res["answer"].lower())

    @patch("ai.llm_assistant.requests.post")
    def test_gemini_grounded_http_200_success(self, mock_post):
        mock_post.return_value = _mock_gemini_response(
            200,
            "Tổng doanh thu Shopee của bạn đạt **68,000,000 ₫** dựa trên dữ liệu đã xác thực.",
        )

        history = [
            {"role": "user", "content": "Cho tôi xem tình hình Shopee"},
            {"role": "assistant", "content": "Shopee hiện có doanh thu 68,000,000 ₫."},
        ]
        res = answer_with_hybrid_ai(
            query="Doanh thu Shopee là bao nhiêu?",
            df=self.df,
            data_source="Mô phỏng (6 tháng)",
            chat_history=history,
            use_llm=True,
            chatbot=self.bot,
            api_key="fake_gemini_key_for_test",
            model="gemini-2.5-flash",
        )

        self.assertEqual(res["engine"], "gemini_grounded")
        self.assertEqual(res["model"], "gemini-2.5-flash")
        self.assertIn("68,000,000 ₫", res["answer"])
        mock_post.assert_called_once()
        # Verify payload contains VERIFIED_DATA_CONTEXT and history turns
        sent_json = mock_post.call_args.kwargs["json"]
        self.assertIn("system_instruction", sent_json)
        self.assertEqual(len(sent_json["contents"]), 3)  # 2 history msgs + 1 current user msg
        self.assertIn("VERIFIED_DATA_CONTEXT", sent_json["contents"][-1]["parts"][0]["text"])

    def test_gemini_missing_key_falls_back_to_local_nlp(self):
        res = answer_with_hybrid_ai(
            query="Doanh thu Shopee là bao nhiêu?",
            df=self.df,
            use_llm=True,
            chatbot=self.bot,
            api_key="",
        )
        self.assertEqual(res["engine"], "local_fallback")
        self.assertIn("GEMINI_API_KEY", res["fallback_reason"])
        self.assertIn("68,000,000 ₫", res["answer"])

    @patch("ai.llm_assistant.requests.post")
    def test_gemini_http_429_and_timeout_auto_fallback(self, mock_post):
        # Case 1: HTTP 429
        mock_post.return_value = _mock_gemini_response(429, "")
        res_429 = answer_with_hybrid_ai(
            query="Thuế TNCN & GTGT phải nộp bao nhiêu?",
            df=self.df,
            use_llm=True,
            chatbot=self.bot,
            api_key="fake_key",
        )
        self.assertEqual(res_429["engine"], "local_fallback")
        self.assertIn("429", res_429["fallback_reason"])
        self.assertIn("5%", res_429["answer"])

        # Case 2: Timeout
        mock_post.side_effect = requests.Timeout("timeout")
        res_to = answer_with_hybrid_ai(
            query="Doanh thu Shopee là bao nhiêu?",
            df=self.df,
            use_llm=True,
            chatbot=self.bot,
            api_key="fake_key",
        )
        self.assertEqual(res_to["engine"], "local_fallback")
        self.assertIn("quá thời gian chờ", res_to["fallback_reason"].lower())
        self.assertIn("68,000,000 ₫", res_to["answer"])

    def test_normalize_gemini_model_strips_prefix_and_whitespace(self):
        self.assertEqual(normalize_gemini_model("  models/gemini-3.5-flash-lite  "), "gemini-3.5-flash-lite")
        self.assertEqual(normalize_gemini_model("models/models/gemini-3.5-flash"), "gemini-3.5-flash")
        self.assertEqual(normalize_gemini_model('"gemini-2.5-flash"'), "gemini-2.5-flash")
        self.assertEqual(normalize_gemini_model("   "), "gemini-3.5-flash-lite")

    @patch("ai.llm_assistant.requests.post")
    def test_gemini_http_404_retries_fallback_model_and_succeeds(self, mock_post):
        def fake_post(url, params=None, json=None, headers=None, timeout=None):
            # Ensure URL never duplicates 'models/models/'
            self.assertNotIn("models/models/", url)
            if "/models/gemini-2.5-flash:generateContent" in url:
                r404 = MagicMock()
                r404.status_code = 404
                r404.json.return_value = {"error": {"status": "NOT_FOUND", "message": "Model unavailable"}}
                return r404
            return _mock_gemini_response(200, "Doanh thu Shopee đạt **68,000,000 ₫**.")

        mock_post.side_effect = fake_post
        res = answer_with_hybrid_ai(
            query="Doanh thu Shopee là bao nhiêu?",
            df=self.df,
            use_llm=True,
            chatbot=self.bot,
            api_key="fake_key",
            model="models/gemini-2.5-flash",
        )
        self.assertEqual(res["engine"], "gemini_grounded")
        self.assertEqual(res["model"], "gemini-3.5-flash-lite")
        self.assertIn("68,000,000 ₫", res["answer"])
        self.assertEqual(mock_post.call_count, 2)

    def test_build_verified_context_structure(self):
        ctx = build_verified_context(self.df, data_source="Mô phỏng (6 tháng)")
        self.assertIn("kpis", ctx)
        self.assertIn("by_platform", ctx)
        self.assertIn("by_month", ctx)
        self.assertIn("top_5_products", ctx)
        self.assertIn("top_3_low_roi_ad_burn_products", ctx)
        self.assertIn("forecast", ctx)
        self.assertIn("tax_simulation", ctx)
        self.assertEqual(ctx["tax_simulation"]["pit_rate_pct"], 5)
        self.assertEqual(ctx["tax_simulation"]["vat_rate_pct"], 5)
        self.assertEqual(ctx["tax_simulation"]["annual_threshold_vnd"], 1_000_000_000)

    @patch("ai.llm_assistant.requests.post")
    def test_hybrid_ai_defaults_to_offline_opt_in(self, mock_post):
        # Default use_llm must be False (Offline-first privacy: never calls external Gemini API)
        res = answer_with_hybrid_ai(
            query="Doanh thu Shopee là bao nhiêu?",
            df=self.df,
            chatbot=self.bot,
            api_key="fake_key_should_not_be_used",
        )
        self.assertEqual(res["engine"], "local_nlp")
        self.assertIsNone(res["model"])
        mock_post.assert_not_called()

    def test_build_verified_context_excludes_order_id_and_pii(self):
        import json

        df_with_pii = self.df.copy()
        df_with_pii["order_id"] = ["ORD-999001", "ORD-999002", "ORD-999003", "ORD-999004"]
        df_with_pii["customer_name"] = ["Nguyen Van A", "Tran Thi B", "Le Van C", "Pham Thi D"]
        df_with_pii["customer_email"] = ["a@example.com", "b@example.com", "c@example.com", "d@example.com"]
        df_with_pii["phone"] = ["0912345678", "0987654321", "0901234567", "0934567890"]
        df_with_pii["cccd"] = ["001099012345", "001099012346", "001099012347", "001099012348"]

        extra = {
            "upload_summary": {
                "source_filename": "affiliate_orders_7717320156728444678.xlsx",
                "order_ids": ["ORD-999001", "ORD-999002"],
                "customer_email": "secret.creator@example.com",
                "phone": "0912345678",
                "total_rows": 4,
                "settled_count": 4,
                "refunded_orders_count": 0,
                "refunded_items_total": 0,
                "pending_or_other_count": 0,
                "total_gmv": 174_000_000,
                "total_commission": 18_200_000,
                "avg_settlement_days": 7.0,
            }
        }
        ctx = build_verified_context(
            df_with_pii,
            data_source="Upload Dữ liệu Thật (Excel/CSV)",
            extra_context=extra,
        )
        serialized = json.dumps(ctx, ensure_ascii=False)

        for forbidden in [
            "ORD-999001",
            "order_id",
            "Nguyen Van A",
            "a@example.com",
            "secret.creator@example.com",
            "0912345678",
            "001099012345",
            "affiliate_orders_7717320156728444678.xlsx",
        ]:
            self.assertNotIn(forbidden, serialized, f"PII/order identifier leaked into LLM context: {forbidden}")

        # Aggregated anonymous stats remain intact
        self.assertEqual(ctx["tiktok_upload_summary"]["settled_count"], 4)
        self.assertEqual(ctx["tiktok_upload_summary"]["total_gmv"], 174_000_000)


if __name__ == "__main__":
    unittest.main()
