"""
Unit tests for AI modules: Linear Regression forecasting and NLP Chatbot.
Complies with Section 23 of requirements.
"""

import unittest
import pandas as pd
from ai.linear_regression import (
    train_and_forecast_monthly_revenue,
    evaluate_walk_forward_backtest,
)
from ai.chatbot import AffiliateChatbotAssistant


class TestAIModules(unittest.TestCase):

    def test_forecast_sufficient_data(self):
        # 6 months of historical data
        month_data = pd.DataFrame([
            {"month": "2026-05", "revenue": 100000000},
            {"month": "2026-06", "revenue": 110000000},
            {"month": "2026-07", "revenue": 125000000},
            {"month": "2026-08", "revenue": 140000000},
            {"month": "2026-09", "revenue": 155000000},
            {"month": "2026-10", "revenue": 170000000},
        ])
        res = train_and_forecast_monthly_revenue(month_data)
        self.assertTrue(res["success"])
        self.assertEqual(res["next_month"], "2026-11")
        self.assertGreater(res["forecast_value"], 170000000)
        self.assertIsNotNone(res["mae"])
        self.assertIsNotNone(res["rmse"])
        self.assertIsNotNone(res["r2"])
        self.assertEqual(res["trend_direction"], "Tăng trưởng")

    def test_forecast_insufficient_data(self):
        # Only 2 months of data (must reject)
        short_data = pd.DataFrame([
            {"month": "2026-09", "revenue": 100000000},
            {"month": "2026-10", "revenue": 120000000},
        ])
        res = train_and_forecast_monthly_revenue(short_data)
        self.assertFalse(res["success"])
        self.assertIn("Không đủ dữ liệu", res["message"])
        self.assertIsNone(res["forecast_value"])

    def test_chatbot_intent_classification(self):
        bot = AffiliateChatbotAssistant()

        # Revenue query
        intent, _ = bot.identify_intent("Doanh thu tháng này là bao nhiêu?")
        self.assertEqual(intent, "revenue_query")

        # Product query
        intent, _ = bot.identify_intent("Sản phẩm nào bán chạy nhất?")
        self.assertEqual(intent, "product_comparison")

        # Platform query
        intent, _ = bot.identify_intent("So sánh Shopee và Lazada?")
        self.assertEqual(intent, "platform_comparison")

        # Forecast query
        intent, _ = bot.identify_intent("Dự đoán doanh số tháng tới?")
        self.assertEqual(intent, "forecast_query")

        # Recommendation query
        intent, _ = bot.identify_intent("Gợi ý tối ưu chi phí quảng cáo?")
        self.assertEqual(intent, "campaign_recommendation")

    def test_walk_forward_backtest_compares_lr_vs_baselines(self):
        # Strictly linear 6-month series: LR predicts next step with ~0 error, beating Naive & MA3
        month_data = pd.DataFrame([
            {"month": "2026-05", "revenue": 100_000_000},
            {"month": "2026-06", "revenue": 120_000_000},
            {"month": "2026-07", "revenue": 140_000_000},
            {"month": "2026-08", "revenue": 160_000_000},
            {"month": "2026-09", "revenue": 180_000_000},
            {"month": "2026-10", "revenue": 200_000_000},
        ])
        bt = evaluate_walk_forward_backtest(month_data)
        self.assertTrue(bt["success"])
        self.assertEqual(bt["n_months"], 6)
        self.assertEqual(bt["evaluated_steps"], 3)
        self.assertEqual(bt["evaluated_months"], ["2026-08", "2026-09", "2026-10"])
        self.assertEqual(len(bt["models"]), 3)

        by_key = {m["model_key"]: m for m in bt["models"]}
        self.assertEqual(by_key["linear_regression"]["mae"], 0.0)
        self.assertEqual(by_key["naive_baseline"]["mae"], 20_000_000.0)
        self.assertEqual(by_key["moving_average_3"]["mae"], 40_000_000.0)
        self.assertEqual(bt["best_by_mae"], "linear_regression")
        self.assertTrue(bt["lr_beats_baselines"])

    def test_walk_forward_backtest_volatile_series_honest_insight(self):
        # Oscillating series where Naive/MA3 outperforms univariate Linear Regression
        volatile_data = pd.DataFrame([
            {"month": "2026-05", "revenue": 100_000_000},
            {"month": "2026-06", "revenue": 200_000_000},
            {"month": "2026-07", "revenue": 110_000_000},
            {"month": "2026-08", "revenue": 120_000_000},
            {"month": "2026-09", "revenue": 125_000_000},
            {"month": "2026-10", "revenue": 122_000_000},
        ])
        bt = evaluate_walk_forward_backtest(volatile_data)
        self.assertTrue(bt["success"])
        self.assertFalse(bt["lr_beats_baselines"])
        self.assertIn("hạn chế", bt["insight"].lower())
        self.assertIn("dnn", bt["insight"].lower())

    def test_walk_forward_backtest_requires_at_least_4_months(self):
        short_3m = pd.DataFrame([
            {"month": "2026-08", "revenue": 100_000_000},
            {"month": "2026-09", "revenue": 110_000_000},
            {"month": "2026-10", "revenue": 120_000_000},
        ])
        bt = evaluate_walk_forward_backtest(short_3m)
        self.assertFalse(bt["success"])
        self.assertEqual(bt["evaluated_steps"], 0)
        self.assertIn("4 tháng", bt["message"])


if __name__ == "__main__":
    unittest.main()
