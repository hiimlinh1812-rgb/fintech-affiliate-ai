"""
Unit tests for centralized tax configuration and simulation logic.
"""

import unittest
from config.tax_config import (
    PIT_WITHHOLDING_RATE,
    VAT_WITHHOLDING_RATE,
    ANNUAL_COMMISSION_THRESHOLD,
    ANNUALIZATION_MIN_MONTHS,
    compute_tax_simulation,
)


class TestTaxConfig(unittest.TestCase):

    def test_tax_constants(self):
        self.assertEqual(PIT_WITHHOLDING_RATE, 0.05)
        self.assertEqual(VAT_WITHHOLDING_RATE, 0.05)
        self.assertEqual(ANNUAL_COMMISSION_THRESHOLD, 1_000_000_000)
        self.assertEqual(ANNUALIZATION_MIN_MONTHS, 3)

    def test_withholding_split_and_net_commission(self):
        res = compute_tax_simulation(total_commission=200_000_000, months_count=2)
        self.assertEqual(res["pit_withheld"], 10_000_000)
        self.assertEqual(res["vat_withheld"], 10_000_000)
        self.assertEqual(res["net_commission"], 180_000_000)
        self.assertFalse(res["exceeds_threshold"])
        # Dữ liệu < 3 tháng: không tính ước tính quy đổi 12 tháng
        self.assertIsNone(res["annualized_estimate"])
        self.assertFalse(res["early_warning"])

    def test_early_warning_only_reference_when_annualized_exceeds(self):
        # 600 triệu trong 6 tháng -> lũy kế chưa vượt 1 tỷ, nhưng quy đổi 12 tháng = 1.2 tỷ
        res = compute_tax_simulation(total_commission=600_000_000, months_count=6)
        self.assertFalse(res["exceeds_threshold"])
        self.assertEqual(res["annualized_estimate"], 1_200_000_000)
        self.assertTrue(res["early_warning"])

    def test_exceeds_annual_threshold(self):
        res = compute_tax_simulation(total_commission=1_100_000_000, months_count=6)
        self.assertTrue(res["exceeds_threshold"])
        self.assertFalse(res["early_warning"])


if __name__ == "__main__":
    unittest.main()
