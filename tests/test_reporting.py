"""
Unit tests for PDF & Excel reporting (Unicode Vietnamese font registration & export).
"""

import io
import re
import unittest
import openpyxl
import pandas as pd
from reportlab.pdfbase import pdfmetrics

from services.reporting import (
    export_to_excel,
    export_to_pdf,
    register_vietnamese_pdf_fonts,
)


class TestReportingService(unittest.TestCase):
    def setUp(self):
        self.df = pd.DataFrame([
            {
                "product_id": "SP01",
                "product_name": "Tai nghe Bluetooth chống ồn",
                "category": "Điện tử",
                "platform": "Shopee",
                "revenue": 25_680_334_000,
                "commission": 2_311_230_060,
                "ad_cost": 924_492_024,
                "profit": 1_386_738_036,
                "roi": 2.50,
                "clicks": 10_000,
                "orders": 500,
                "conversion_rate": 5.0,
                "region": "Hanoi",
                "date": "2026-09-01",
                "month": "2026-09",
            },
            {
                "product_id": "TT01",
                "product_name": "Đèn livestream studio",
                "category": "Phụ kiện",
                "platform": "TikTok Shop",
                "revenue": 12_000_000,
                "commission": 1_200_000,
                "ad_cost": 400_000,
                "profit": 800_000,
                "roi": 3.00,
                "clicks": 2_000,
                "orders": 120,
                "conversion_rate": 6.0,
                "region": "Ho Chi Minh",
                "date": "2026-09-02",
                "month": "2026-09",
            },
        ])
        self.platform_summary = pd.DataFrame([
            {
                "platform": "Shopee",
                "revenue": 25_680_334_000,
                "commission": 2_311_230_060,
                "ad_cost": 924_492_024,
                "profit": 1_386_738_036,
                "roi": 2.50,
            },
            {
                "platform": "TikTok Shop",
                "revenue": 12_000_000,
                "commission": 1_200_000,
                "ad_cost": 400_000,
                "profit": 800_000,
                "roi": 3.00,
            },
        ])
        self.month_summary = pd.DataFrame([
            {
                "month": "2026-09",
                "revenue": 25_692_334_000,
                "commission": 2_312_430_060,
                "ad_cost": 924_892_024,
                "profit": 1_387_538_036,
                "roi": 2.50,
                "revenue_growth_%": 0.0,
            }
        ])

    def test_register_vietnamese_pdf_fonts(self):
        font_reg, font_bold = register_vietnamese_pdf_fonts()
        registered = set(pdfmetrics.getRegisteredFontNames())

        self.assertIn(font_reg, registered)
        self.assertIn(font_bold, registered)
        self.assertNotIn("Helvetica", font_reg)
        self.assertNotIn("Helvetica", font_bold)

        # Ensure registered TrueType font supports Vietnamese diacritics & VND symbol
        reg_font = pdfmetrics.getFont(font_reg)
        for ch in "ĂÂĐÊÔƠƯăâđêôơưắộửệđ₫":
            self.assertIn(
                ord(ch),
                reg_font.face.charWidths,
                f"Registered font missing Vietnamese glyph: {ch!r}",
            )

    def test_export_to_pdf_valid_unicode_bytes(self):
        pdf_bytes = export_to_pdf(
            self.df,
            self.platform_summary,
            {"platform": "Tất cả", "month": "2026-09", "region": "Ho Chi Minh"},
            data_source="Upload Dữ liệu Thật (Excel/CSV)",
        )
        self.assertIsInstance(pdf_bytes, bytes)
        self.assertTrue(pdf_bytes.startswith(b"%PDF-"))
        self.assertGreater(len(pdf_bytes), 5_000)
        # Embedded TrueType font + Unicode ToUnicode CMap
        self.assertIn(b"/FontFile2", pdf_bytes)
        self.assertIn(b"/ToUnicode", pdf_bytes)

        basefonts = [
            bf.decode("latin1")
            for bf in re.findall(rb"/BaseFont\s*/([^\s/\]]+)", pdf_bytes)
        ]
        embedded_tt = [bf for bf in basefonts if "+" in bf]
        self.assertGreaterEqual(
            len(embedded_tt),
            2,
            f"Expected both Regular and Bold embedded TrueType fonts, got {basefonts}",
        )

    def test_export_to_pdf_legacy_signature_and_empty_df(self):
        # 3-arg call without explicit data_source must remain backward-compatible
        pdf_default = export_to_pdf(
            self.df,
            self.platform_summary,
            {"platform": "Shopee", "month": "Tất cả", "region": "Hanoi"},
        )
        self.assertTrue(pdf_default.startswith(b"%PDF-"))

        pdf_empty = export_to_pdf(
            pd.DataFrame(),
            pd.DataFrame(),
            {"platform": "Tất cả", "month": "Tất cả", "region": "Tất cả"},
        )
        self.assertTrue(pdf_empty.startswith(b"%PDF-"))

    def test_export_to_excel_formats_region_without_mutating_df(self):
        excel_bytes = export_to_excel(
            self.df,
            self.platform_summary,
            self.month_summary,
            {"platform": "Tất cả", "month": "2026-09", "region": "Hanoi"},
        )
        wb = openpyxl.load_workbook(io.BytesIO(excel_bytes))
        self.assertEqual(wb["Tổng Quan & Bộ Lọc"]["C8"].value, "Hà Nội")

        ws_detail = wb["Dữ Liệu Chi Tiết"]
        headers = [cell.value for cell in ws_detail[1]]
        region_col = headers.index("region") + 1
        exported_regions = [
            ws_detail.cell(row=r, column=region_col).value
            for r in range(2, ws_detail.max_row + 1)
        ]
        self.assertEqual(exported_regions, ["Hà Nội", "TP. Hồ Chí Minh"])
        # Original DataFrame must stay untouched
        self.assertEqual(self.df["region"].tolist(), ["Hanoi", "Ho Chi Minh"])


if __name__ == "__main__":
    unittest.main()
