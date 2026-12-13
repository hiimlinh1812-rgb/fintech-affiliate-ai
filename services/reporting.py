"""
Reporting & Export Service
Generates Excel (.xlsx) and PDF (.pdf) reports reflecting the current filtered view.
Complies with Section 11 of requirements and Section 1.3.6 of CNDVTC.docx.
"""

import importlib.util
import io
import os
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional, Tuple
from xml.sax.saxutils import escape
import pandas as pd
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

from services.analytics import format_region_label

_PDF_FONT_REGULAR = "FintechVN"
_PDF_FONT_BOLD = "FintechVN-Bold"
_PDF_FONT_FAMILY = "FintechVNFamily"


def _find_unicode_font_pair() -> Optional[Tuple[str, str]]:
    """
    Locates a (regular_ttf, bold_ttf) TrueType font pair supporting full Vietnamese
    diacritics and the VND currency symbol ('đ', '₫').

    Search priority:
      1. Project-local assets/fonts/ directory
      2. Standard Windows system fonts (Arial -> Tahoma -> Segoe UI)
      3. Matplotlib bundled DejaVuSans (resolved via find_spec without importing matplotlib)
         and common Linux / macOS system Unicode fonts.
    """
    project_root = Path(__file__).resolve().parent.parent
    local_fonts_dir = project_root / "assets" / "fonts"

    candidates = [
        # 1. Project-local fonts
        (local_fonts_dir / "Inter-Regular.ttf", local_fonts_dir / "Inter-Bold.ttf"),
        (local_fonts_dir / "Roboto-Regular.ttf", local_fonts_dir / "Roboto-Bold.ttf"),
        (local_fonts_dir / "NotoSans-Regular.ttf", local_fonts_dir / "NotoSans-Bold.ttf"),
        (local_fonts_dir / "DejaVuSans.ttf", local_fonts_dir / "DejaVuSans-Bold.ttf"),
        (local_fonts_dir / "arial.ttf", local_fonts_dir / "arialbd.ttf"),
    ]

    # 2. Windows system fonts
    win_dir = os.environ.get("WINDIR", r"C:\Windows")
    win_fonts_dir = Path(win_dir) / "Fonts"
    candidates.extend([
        (win_fonts_dir / "arial.ttf", win_fonts_dir / "arialbd.ttf"),
        (win_fonts_dir / "tahoma.ttf", win_fonts_dir / "tahomabd.ttf"),
        (win_fonts_dir / "segoeui.ttf", win_fonts_dir / "segoeuib.ttf"),
    ])

    # 3a. Matplotlib bundled DejaVuSans (without importing matplotlib)
    mpl_spec = importlib.util.find_spec("matplotlib")
    if mpl_spec and mpl_spec.submodule_search_locations:
        mpl_ttf_dir = Path(mpl_spec.submodule_search_locations[0]) / "mpl-data" / "fonts" / "ttf"
        candidates.append((mpl_ttf_dir / "DejaVuSans.ttf", mpl_ttf_dir / "DejaVuSans-Bold.ttf"))

    # 3b. Linux & macOS system Unicode fonts
    candidates.extend([
        (
            Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
            Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
        ),
        (
            Path("/usr/share/fonts/TTF/DejaVuSans.ttf"),
            Path("/usr/share/fonts/TTF/DejaVuSans-Bold.ttf"),
        ),
        (
            Path("/usr/share/fonts/dejavu/DejaVuSans.ttf"),
            Path("/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf"),
        ),
        (
            Path("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"),
            Path("/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"),
        ),
        (
            Path("/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf"),
            Path("/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf"),
        ),
        (
            Path("/System/Library/Fonts/Supplemental/Arial.ttf"),
            Path("/System/Library/Fonts/Supplemental/Arial Bold.ttf"),
        ),
        (
            Path("/Library/Fonts/Arial.ttf"),
            Path("/Library/Fonts/Arial Bold.ttf"),
        ),
    ])

    for regular_path, bold_path in candidates:
        if regular_path.is_file():
            resolved_bold = bold_path if bold_path.is_file() else regular_path
            return str(regular_path), str(resolved_bold)

    # Fallback: any .ttf placed manually inside assets/fonts/
    if local_fonts_dir.is_dir():
        any_ttfs = sorted(local_fonts_dir.glob("*.ttf"))
        if any_ttfs:
            regular_fallback = str(any_ttfs[0])
            bold_fallback = next(
                (str(p) for p in any_ttfs if "bold" in p.stem.lower() or p.stem.lower().endswith("bd")),
                regular_fallback,
            )
            return regular_fallback, bold_fallback

    return None


def register_vietnamese_pdf_fonts() -> Tuple[str, str]:
    """
    Registers a Vietnamese Unicode TrueType font pair (Regular + Bold) with ReportLab.
    Returns (regular_font_name, bold_font_name).
    """
    registered = set(pdfmetrics.getRegisteredFontNames())
    if _PDF_FONT_REGULAR in registered and _PDF_FONT_BOLD in registered:
        return _PDF_FONT_REGULAR, _PDF_FONT_BOLD

    font_pair = _find_unicode_font_pair()
    if font_pair is None:
        raise RuntimeError(
            "Không tìm thấy font TrueType hỗ trợ tiếng Việt Unicode "
            "(đã tìm trong assets/fonts/, thư mục font hệ thống và matplotlib DejaVuSans)."
        )

    regular_path, bold_path = font_pair
    pdfmetrics.registerFont(TTFont(_PDF_FONT_REGULAR, regular_path))
    pdfmetrics.registerFont(TTFont(_PDF_FONT_BOLD, bold_path))
    pdfmetrics.registerFontFamily(
        _PDF_FONT_FAMILY,
        normal=_PDF_FONT_REGULAR,
        bold=_PDF_FONT_BOLD,
        italic=_PDF_FONT_REGULAR,
        boldItalic=_PDF_FONT_BOLD,
    )
    return _PDF_FONT_REGULAR, _PDF_FONT_BOLD


def export_to_excel(df: pd.DataFrame, platform_summary: pd.DataFrame, month_summary: pd.DataFrame, filters: Dict[str, str]) -> bytes:
    """
    Creates a multi-tab professional Excel workbook:
      - Sheet 1: Tổng quan KPI & Lọc
      - Sheet 2: Báo cáo theo Nền Tảng
      - Sheet 3: Báo cáo theo Tháng
      - Sheet 4: Chi tiết Dữ liệu
    """
    wb = openpyxl.Workbook()
    # Sheet 1: Overview
    ws_meta = wb.active
    ws_meta.title = "Tổng Quan & Bộ Lọc"

    # Header styling
    header_fill = PatternFill(start_color="1E3A8A", end_color="1E3A8A", fill_type="solid")
    header_font = Font(name="Segoe UI", size=11, bold=True, color="FFFFFF")
    title_font = Font(name="Segoe UI", size=15, bold=True, color="1E3A8A")
    regular_font = Font(name="Segoe UI", size=10)
    bold_font = Font(name="Segoe UI", size=10, bold=True)
    border_thin = Border(
        left=Side(style='thin', color='E2E8F0'),
        right=Side(style='thin', color='E2E8F0'),
        top=Side(style='thin', color='E2E8F0'),
        bottom=Side(style='thin', color='E2E8F0')
    )

    # Title
    ws_meta["B2"] = "BÁO CÁO HIỆU QUẢ TIẾP THỊ LIÊN KẾT"
    ws_meta["B2"].font = title_font
    ws_meta["B3"] = f"Thời gian trích xuất: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}"
    ws_meta["B3"].font = regular_font

    # Filters block
    ws_meta["B5"] = "BỘ LỌC ĐANG ÁP DỤNG"
    ws_meta["B5"].font = bold_font
    ws_meta["B6"] = "Nền tảng (Platform):"
    ws_meta["C6"] = filters.get("platform", "Tất cả")
    ws_meta["B7"] = "Tháng (Month):"
    ws_meta["C7"] = filters.get("month", "Tất cả")
    ws_meta["B8"] = "Khu vực (Region):"
    ws_meta["C8"] = format_region_label(filters.get("region", "Tất cả"))

    # KPI summary block
    total_rev = df["revenue"].sum() if not df.empty else 0
    total_comm = df["commission"].sum() if not df.empty else 0
    total_profit = df["profit"].sum() if not df.empty else 0
    total_ads = df["ad_cost"].sum() if not df.empty else 0
    avg_roi = round(total_comm / total_ads, 2) if total_ads > 0 else 0.0

    ws_meta["B10"] = "CHỈ SỐ TÀI CHÍNH CHÍNH"
    ws_meta["B10"].font = bold_font
    ws_meta["B11"] = "Tổng Doanh Thu (GMV):"
    ws_meta["C11"] = f"{int(total_rev):,} VND"
    ws_meta["B12"] = "Tổng Hoa Hồng:"
    ws_meta["C12"] = f"{int(total_comm):,} VND"
    ws_meta["B13"] = "Tổng Chi Phí Quảng Cáo:"
    ws_meta["C13"] = f"{int(total_ads):,} VND"
    ws_meta["B14"] = "Lợi Nhuận Hoạt Động (Trước Thuế):"
    ws_meta["C14"] = f"{int(total_profit):,} VND"
    ws_meta["B15"] = "Hệ Số ROI Trung Bình:"
    ws_meta["C15"] = f"{avg_roi:.2f}x"

    for r in range(5, 16):
        ws_meta[f"B{r}"].font = bold_font
        ws_meta[f"C{r}"].font = regular_font

    ws_meta.column_dimensions["B"].width = 28
    ws_meta.column_dimensions["C"].width = 30

    # Sheet 2: Platform Breakdown
    if not platform_summary.empty:
        ws_plat = wb.create_sheet(title="Theo Nền Tảng")
        cols = list(platform_summary.columns)
        ws_plat.append(cols)
        for _, row in platform_summary.iterrows():
            ws_plat.append(list(row))
        _style_sheet_headers(ws_plat, header_fill, header_font, border_thin)

    # Sheet 3: Monthly Breakdown
    if not month_summary.empty:
        ws_month = wb.create_sheet(title="Theo Tháng")
        cols = list(month_summary.columns)
        ws_month.append(cols)
        for _, row in month_summary.iterrows():
            ws_month.append(list(row))
        _style_sheet_headers(ws_month, header_fill, header_font, border_thin)

    # Sheet 4: Raw / Filtered Records
    ws_data = wb.create_sheet(title="Dữ Liệu Chi Tiết")
    if not df.empty:
        display_cols = [c for c in df.columns if c != "month"]
        export_detail = df[display_cols].copy()
        if "region" in export_detail.columns:
            export_detail["region"] = export_detail["region"].map(format_region_label)
        ws_data.append(display_cols)
        for _, row in export_detail.iterrows():
            ws_data.append(list(row))
        _style_sheet_headers(ws_data, header_fill, header_font, border_thin)

    output = io.BytesIO()
    wb.save(output)
    return output.getvalue()


def _style_sheet_headers(ws, fill, font, border):
    """Utility to style header row and auto-adjust column width."""
    for col_idx, col in enumerate(ws.iter_cols(1, ws.max_column), 1):
        cell = ws.cell(row=1, column=col_idx)
        cell.fill = fill
        cell.font = font
        cell.alignment = Alignment(horizontal="center", vertical="center")
        
        max_len = max(len(str(ws.cell(row=r, column=col_idx).value or '')) for r in range(1, min(ws.max_row + 1, 30)))
        col_letter = get_column_letter(col_idx)
        ws.column_dimensions[col_letter].width = max(max_len + 3, 12)


def export_to_pdf(
    df: pd.DataFrame,
    platform_summary: pd.DataFrame,
    filters: Dict[str, Any],
    data_source: str = "Mô phỏng (6 tháng)",
) -> bytes:
    """
    Generates a Unicode Vietnamese PDF report using ReportLab.
    Contains summary metadata, KPI table, Platform breakdown, and scope disclaimer.
    """
    font_regular, font_bold = register_vietnamese_pdf_fonts()
    filters = filters or {}
    resolved_source = (
        data_source
        if data_source != "Mô phỏng (6 tháng)" or not filters.get("data_source")
        else str(filters.get("data_source"))
    )

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=36,
        leftMargin=36,
        topMargin=36,
        bottomMargin=36
    )

    title_style = ParagraphStyle(
        "ReportTitle",
        fontSize=16,
        leading=21,
        textColor=colors.HexColor("#1E3A8A"),
        fontName=font_bold,
        spaceAfter=6
    )
    subtitle_style = ParagraphStyle(
        "ReportSubtitle",
        fontSize=9,
        leading=13,
        textColor=colors.HexColor("#64748B"),
        fontName=font_regular,
        spaceAfter=14
    )
    heading_style = ParagraphStyle(
        "Heading",
        fontSize=12,
        leading=16,
        textColor=colors.HexColor("#0F172A"),
        fontName=font_bold,
        spaceBefore=10,
        spaceAfter=6
    )
    body_style = ParagraphStyle(
        "Body",
        fontSize=8.5,
        leading=12.5,
        textColor=colors.HexColor("#334155"),
        fontName=font_regular
    )

    story = []

    # Title & Subtitle
    story.append(Paragraph("FINTECH AFFILIATE - BÁO CÁO DOANH THU", title_style))
    story.append(Paragraph(
        f"Xuất ngày: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')} | "
        f"Nguồn dữ liệu: {escape(str(resolved_source))}<br/>"
        f"Bộ lọc: Sàn: {escape(str(filters.get('platform', 'Tất cả')))} | "
        f"Tháng: {escape(str(filters.get('month', 'Tất cả')))} | "
        f"Khu vực: {escape(format_region_label(filters.get('region', 'Tất cả')))}",
        subtitle_style
    ))
    story.append(Spacer(1, 8))

    # KPI Summary Section
    story.append(Paragraph("1. Tổng Hợp Chỉ Số Hiệu Suất Chính (KPI)", heading_style))

    total_rev = df["revenue"].sum() if not df.empty else 0
    total_comm = df["commission"].sum() if not df.empty else 0
    total_profit = df["profit"].sum() if not df.empty else 0
    total_ads = df["ad_cost"].sum() if not df.empty else 0
    avg_roi = round(total_comm / total_ads, 2) if total_ads > 0 else 0.0
    total_orders = df["orders"].sum() if not df.empty else 0
    total_clicks = df["clicks"].sum() if not df.empty else 0
    cr = round(total_orders / total_clicks * 100, 2) if total_clicks > 0 else 0.0

    kpi_data = [
        ["Chỉ số", "Giá trị đạt được", "Đơn vị tính"],
        ["Tổng Doanh Thu (GMV)", f"{int(total_rev):,} VND", "Doanh thu bán hàng"],
        ["Tổng Hoa Hồng", f"{int(total_comm):,} VND", "Thu nhập sàn chi trả"],
        ["Tổng Chi Phí Quảng Cáo", f"{int(total_ads):,} VND", "Chi phí chiến dịch"],
        ["Lợi Nhuận Hoạt Động (Trước Thuế)", f"{int(total_profit):,} VND", "Hoa hồng - Chi phí Ads"],
        ["ROI Trung Bình", f"{avg_roi:.2f}x", "Tỷ suất sinh lời"],
        ["Tỷ Lệ Chuyển Đổi (CR)", f"{cr:.2f}%", "Đơn hàng / Lượt nhấp"],
        ["Tổng Số Đơn Hàng", f"{int(total_orders):,}", "Đơn hàng thành công"]
    ]

    t_kpi = Table(kpi_data, colWidths=[180, 180, 160])
    t_kpi.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1E3A8A')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('FONTNAME', (0, 0), (-1, 0), font_bold),
        ('FONTNAME', (0, 1), (-1, -1), font_regular),
        ('FONTSIZE', (0, 0), (-1, 0), 9),
        ('FONTSIZE', (0, 1), (-1, -1), 9),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#CBD5E1')),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F8FAFC')])
    ]))
    story.append(t_kpi)
    story.append(Spacer(1, 14))

    # Platform Breakdown Section
    story.append(Paragraph("2. So Sánh Hiệu Quả Các Nền Tảng (Shopee, Lazada, TikTok Shop)", heading_style))

    if not platform_summary.empty:
        plat_rows = [["Nền Tảng", "Doanh Thu (GMV)", "Hoa Hồng", "Chi Phí Ads", "Lợi Nhuận (Trước Thuế)", "ROI"]]
        for _, r in platform_summary.iterrows():
            plat_rows.append([
                str(r.get("platform", "")),
                f"{int(r.get('revenue', 0)):,} ₫",
                f"{int(r.get('commission', 0)):,} ₫",
                f"{int(r.get('ad_cost', 0)):,} ₫",
                f"{int(r.get('profit', 0)):,} ₫",
                f"{r.get('roi', 0):.2f}x"
            ])
        t_plat = Table(plat_rows, colWidths=[72, 96, 88, 84, 128, 52])
        t_plat.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0F766E')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('FONTNAME', (0, 0), (-1, 0), font_bold),
            ('FONTNAME', (0, 1), (-1, -1), font_regular),
            ('FONTSIZE', (0, 0), (-1, 0), 8),
            ('FONTSIZE', (0, 1), (-1, -1), 8),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
            ('TOPPADDING', (0, 0), (-1, -1), 5),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#CBD5E1')),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F0FDFA')])
        ]))
        story.append(t_plat)
    else:
        story.append(Paragraph("Không có dữ liệu cho bộ lọc hiện tại.", body_style))

    story.append(Spacer(1, 14))

    # Scope & Disclaimer
    story.append(Paragraph("3. Ghi Chú & Phạm Vi Báo Cáo", heading_style))
    story.append(Paragraph(
        "Báo cáo này được kết xuất tự động từ hệ thống Fintech Affiliate AI "
        "(hỗ trợ 3 chế độ nguồn dữ liệu: Mô phỏng 6 tháng, Upload dữ liệu đối soát Excel/CSV "
        "và Live API AccessTrade). Số liệu trong báo cáo phản ánh đúng nguồn dữ liệu và bộ lọc "
        "tại thời điểm xuất. Các chỉ số lợi nhuận hoạt động (trước thuế), dự báo AI và mô phỏng "
        "thuế TNCN/GTGT chỉ mang tính chất tham khảo, không thay thế báo cáo tài chính hoặc "
        "tư vấn thuế chính thức.",
        body_style
    ))

    doc.build(story)
    return buffer.getvalue()
