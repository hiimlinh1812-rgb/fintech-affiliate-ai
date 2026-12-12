"""
Unit tests for TikTok Shop Smart Data Uploader (Excel/CSV).
Verifies dot-separated VND currency parsing, Vietnamese schema mapping,
settlement filtering, zero-clicks safety, ad cost allocation, and 2-month AI fallback.
"""

import io
import unittest
import openpyxl
import pandas as pd

from services.connectors.tiktok_uploader import (
    parse_tiktok_vnd,
    parse_tiktok_affiliate_file,
    apply_additional_ad_cost,
)
from services.metrics import compute_kpis
from services.analytics import aggregate_by_month
from ai.linear_regression import train_and_forecast_monthly_revenue


def _build_tiktok_excel_bytes(rows, headers) -> bytes:
    """Creates an in-memory .xlsx file storing every cell as string like TikTok Shop exports."""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(headers)
    for r in rows:
        ws.append([str(v) if v is not None else "" for v in r])
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


class TestTikTokUploader(unittest.TestCase):

    def test_parse_tiktok_vnd_dot_thousands(self):
        self.assertEqual(parse_tiktok_vnd("128.999"), 128999.0)
        self.assertEqual(parse_tiktok_vnd("12.900"), 12900.0)
        self.assertEqual(parse_tiktok_vnd("1.250.000"), 1250000.0)
        self.assertEqual(parse_tiktok_vnd("128.999 ₫"), 128999.0)
        self.assertEqual(parse_tiktok_vnd("128,999"), 128999.0)
        self.assertEqual(parse_tiktok_vnd("1.250.000,00"), 1250000.0)
        self.assertEqual(parse_tiktok_vnd("0.00"), 0.0)
        self.assertEqual(parse_tiktok_vnd("-"), 0.0)
        self.assertEqual(parse_tiktok_vnd(""), 0.0)
        self.assertEqual(parse_tiktok_vnd(None), 0.0)

    def test_parse_tiktok_excel_schema_mapping_and_settlement(self):
        headers = [
            "ID đơn hàng",
            "ID sản phẩm",
            "Tên sản phẩm",
            "Giá",
            "GMV",
            "Tổng số tiền nhận được cuối cùng",
            "Hoa hồng tiêu chuẩn",
            "Số món bán ra",
            "Số món đã hoàn tiền",
            "Trạng thái quyết toán đơn hàng",
            "Ngày đặt hàng",
            "Thời gian quyết toán",
            "Tên cửa hàng",
            "Loại nội dung",
        ]
        rows = [
            # Settled order 1: uses final commission ('12.900')
            [
                "ORD001", "TT_P01", "Son dưỡng môi nội địa", "128.999", "128.999",
                "12.900", "10.000", "1", "0", "Đã quyết toán",
                "15/07/2025 10:30:00", "22/07/2025 10:30:00", "Beauty Official", "Video",
            ],
            # Settled order 2 (same product, same day -> must NOT be deduplicated away)
            # Final commission blank -> fallback to standard commission ('25.000')
            [
                "ORD002", "TT_P01", "Son dưỡng môi nội địa", "128.999", "257.998",
                "-", "25.000", "2", "0", "Đã quyết toán",
                "15/07/2025 14:20:00", "25/07/2025 14:20:00", "", "Livestream",
            ],
            # Refunded order -> excluded from settled active df, tracked in summary
            [
                "ORD003", "TT_P02", "Áo thun cotton", "199.000", "199.000",
                "0", "19.900", "1", "1", "Không đủ điều kiện",
                "05/08/2025 09:00:00", "", "Fashion Store", "Video",
            ],
        ]

        xlsx_bytes = _build_tiktok_excel_bytes(rows, headers)
        result = parse_tiktok_affiliate_file(
            xlsx_bytes,
            filename="affiliate_orders_2025.xlsx",
            only_settled=True,
            extra_ad_cost=10_000,
        )

        df = result["df"]
        summary = result["summary"]

        # Only 2 settled orders active; all 3 counted in total_rows
        self.assertEqual(summary["total_rows"], 3)
        self.assertEqual(summary["settled_count"], 2)
        self.assertEqual(summary["refunded_orders_count"], 1)
        self.assertEqual(summary["refunded_items_total"], 1)
        self.assertEqual(summary["avg_settlement_days"], 8.5)
        self.assertEqual(len(df), 2)

        # Verify dot-thousands currency conversion
        self.assertEqual(int(df["revenue"].sum()), 128999 + 257998)
        self.assertEqual(int(df["commission"].sum()), 12900 + 25000)
        self.assertEqual(int(df["ad_cost"].sum()), 10000)
        self.assertEqual(int(df["profit"].sum()), (12900 + 25000) - 10000)
        self.assertEqual(df.iloc[0]["platform"], "TikTok Shop")
        self.assertEqual(df.iloc[0]["region"], "Toàn quốc (TikTok Shop)")
        self.assertEqual(df.iloc[0]["category"], "Beauty Official")
        self.assertEqual(df.iloc[1]["category"], "Livestream")
        self.assertEqual(df.iloc[0]["date"], "2025-07-15")
        self.assertEqual(df.iloc[0]["month"], "2025-07")

    def test_csv_zero_clicks_and_two_month_forecast_safety(self):
        csv_text = (
            "ID sản phẩm,Tên sản phẩm,Giá,GMV,Hoa hồng tiêu chuẩn,Số món bán ra,"
            "Số món đã hoàn tiền,Trạng thái quyết toán đơn hàng,Ngày đặt hàng,Tên cửa hàng\n"
            "P1,Kem chống nắng,250.000,250.000,25.000,1,0,Đã quyết toán,10/07/2025 08:00:00,Shop A\n"
            "P2,Sữa rửa mặt,150.000,300.000,30.000,2,0,Đã quyết toán,12/08/2025 18:30:00,Shop B\n"
        )
        result = parse_tiktok_affiliate_file(
            csv_text.encode("utf-8-sig"),
            filename="tiktok_orders.csv",
            only_settled=True,
        )
        df = result["df"]
        self.assertEqual(len(df), 2)
        self.assertEqual(int(df["clicks"].sum()), 0)

        # KPIs with clicks=0 and ad_cost=0 must NOT raise ZeroDivisionError
        kpis = compute_kpis(df)
        self.assertEqual(kpis["total_clicks"], 0)
        self.assertEqual(kpis["conversion_rate"], 0.0)
        self.assertEqual(kpis["total_revenue"], 550000.0)
        self.assertEqual(kpis["total_commission"], 55000.0)
        self.assertEqual(kpis["avg_roi"], 0.0)

        # Adding ad cost updates profit and ROI cleanly
        df_ads = apply_additional_ad_cost(df, extra_ad_cost=22_000)
        kpis_ads = compute_kpis(df_ads)
        self.assertEqual(kpis_ads["total_ad_cost"], 22000.0)
        self.assertEqual(kpis_ads["total_profit"], 33000.0)
        self.assertEqual(kpis_ads["avg_roi"], 2.5)

        # 2 months of data -> forecast safely returns success=False with friendly note
        month_summary = aggregate_by_month(df)
        self.assertEqual(len(month_summary), 2)
        fc = train_and_forecast_monthly_revenue(month_summary)
        self.assertFalse(fc["success"])
        self.assertIn("tối thiểu 3 tháng", fc["message"])


if __name__ == "__main__":
    unittest.main()
