"""
Legal & Tax Information Page
Provides educational guidelines, regulatory policies, and interactive tax simulation
aligned with Law on Personal Income Tax No. 109/2025/QH15 (point d, clause 3, Art. 7),
Law on E-Commerce No. 122/2025/QH15, Decrees 68/2026/ND-CP & 141/2026/ND-CP,
and Official Letter 7403/CT-TMDT (06/10/2026).
"""

import streamlit as st
import pandas as pd

from config.tax_config import (
    PIT_WITHHOLDING_RATE,
    VAT_WITHHOLDING_RATE,
    ANNUAL_COMMISSION_THRESHOLD,
    ANNUALIZATION_MIN_MONTHS,
    SIMULATION_DISCLAIMER,
    LEGAL_SOURCES,
    compute_tax_simulation,
)


def _count_months_in_df(df: pd.DataFrame) -> int:
    """Đếm số tháng duy nhất có trong DataFrame đang lọc."""
    if df is None or df.empty:
        return 0
    if "month" in df.columns:
        return int(df["month"].dropna().astype(str).nunique())
    if "date" in df.columns:
        parsed = pd.to_datetime(df["date"], errors="coerce").dropna()
        return int(parsed.dt.strftime("%Y-%m").nunique())
    return 0


def render_legal_tax_page(df: pd.DataFrame = None, *args, **kwargs):
    """Renders educational information and simulation for tax obligations."""
    if df is None:
        try:
            from services.data_loader import load_affiliate_data
            df, _ = load_affiliate_data()
        except Exception:
            df = pd.DataFrame()

    st.markdown("## Hỗ Trợ Pháp Lý & Cảnh Báo Thuế TNCN")
    st.warning(f"**Lưu ý:** {SIMULATION_DISCLAIMER}")
    st.markdown("---")

    # LIVE TAX SIMULATION & ALERT MODULE
    st.subheader("Mô Phỏng & Cảnh Báo Nghĩa Vụ Thuế TNCN Tự Động")

    total_commission = (
        float(df["commission"].sum())
        if (df is not None and not df.empty and "commission" in df.columns)
        else 0.0
    )
    months_count = _count_months_in_df(df)
    sim = compute_tax_simulation(total_commission=total_commission, months_count=months_count)

    pit_pct = int(round(PIT_WITHHOLDING_RATE * 100))
    vat_pct = int(round(VAT_WITHHOLDING_RATE * 100))
    scope_label = f"Kỳ đang lọc: {months_count} tháng" if months_count > 0 else "Kỳ đang lọc: chưa có dữ liệu"

    st.caption(
        f"{scope_label} | Cơ sở tính thuế & so sánh ngưỡng: Tổng Hoa Hồng (commission), "
        f"không tính trên GMV (revenue) | Ngưỡng năm dương lịch: {ANNUAL_COMMISSION_THRESHOLD:,} ₫/năm."
    )

    t_col1, t_col2, t_col3, t_col4 = st.columns(4)
    with t_col1:
        st.metric(
            label="Tổng Hoa Hồng Nhận Được",
            value=f"{sim['total_commission']:,} ₫",
            help="Tổng hoa hồng affiliate (commission) trong kỳ đang lọc — cơ sở tính thuế và so sánh ngưỡng"
        )

    with t_col2:
        st.metric(
            label=f"Tạm khấu trừ TNCN {pit_pct}%",
            value=f"{sim['pit_withheld']:,} ₫",
            help=f"Tạm khấu trừ {pit_pct}% thuế TNCN theo {LEGAL_SOURCES['pit_law']} và {LEGAL_SOURCES['official_letter']}"
        )

    with t_col3:
        st.metric(
            label=f"Tạm khấu trừ GTGT {vat_pct}%",
            value=f"{sim['vat_withheld']:,} ₫",
            help=f"Tạm khấu trừ {vat_pct}% thuế GTGT tách riêng phần sàn khấu trừ thực tế trên thị trường"
        )

    with t_col4:
        net_ratio = (
            (sim["net_commission"] / sim["total_commission"] * 100)
            if sim["total_commission"] > 0
            else 0.0
        )
        st.metric(
            label="Hoa Hồng Thực Nhận",
            value=f"{sim['net_commission']:,} ₫",
            delta=f"Sau trừ TNCN {pit_pct}% & GTGT {vat_pct}% ({net_ratio:.0f}%)",
            help="Hoa hồng thực nhận = Tổng Hoa Hồng - Tạm khấu trừ TNCN 5% - Tạm khấu trừ GTGT 5%"
        )

    st.caption(
        f"Ghi chú: Nếu tổng hoa hồng cả năm ≤ {ANNUAL_COMMISSION_THRESHOLD:,} ₫ (1 tỷ đồng/năm), "
        "phần thuế đã tạm khấu trừ (TNCN 5% và GTGT 5%) có thể được bù trừ/hoàn khi quyết toán."
    )

    # Compliance Alert Banner (so sánh trực tiếp Tổng Hoa Hồng lũy kế kỳ đang lọc với ngưỡng 1 tỷ đồng/năm)
    if sim["exceeds_threshold"]:
        st.warning(
            f"**CẢNH BÁO NGHĨA VỤ RÀ SOÁT & QUYẾT TOÁN THUẾ ({scope_label}):**\n\n"
            f"Tổng hoa hồng lũy kế kỳ đang lọc đạt **{sim['total_commission']:,} ₫**, "
            f"vượt ngưỡng **{ANNUAL_COMMISSION_THRESHOLD:,} ₫/năm** (1 tỷ đồng/năm theo {LEGAL_SOURCES['decree_141']}). "
            f"Bạn cần tổng hợp đầy đủ chứng từ khấu trừ thuế điện tử từ các sàn để thực hiện "
            f"**rà soát và quyết toán thuế cuối năm** đúng hạn."
        )
    else:
        st.info(
            f"**TRẠNG THÁI NGHĨA VỤ THUẾ ({scope_label}):**\n\n"
            f"Tổng hoa hồng lũy kế kỳ đang lọc là **{sim['total_commission']:,} ₫**, "
            f"hiện **chưa vượt** ngưỡng **{ANNUAL_COMMISSION_THRESHOLD:,} ₫/năm** (1 tỷ đồng/năm theo {LEGAL_SOURCES['decree_141']}). "
            f"Các sàn TMĐT tạm khấu trừ riêng TNCN {pit_pct}% và GTGT {vat_pct}% tại nguồn; "
            f"nếu tổng hoa hồng cả năm ≤ {ANNUAL_COMMISSION_THRESHOLD:,} ₫, phần đã khấu trừ có thể được bù trừ/hoàn khi quyết toán."
        )

    # Dòng ước tính tham khảo quy đổi 12 tháng (chỉ hiện khi >= 3 tháng, không kích hoạt cảnh báo vượt ngưỡng)
    if sim["annualized_estimate"] is not None:
        if sim["early_warning"]:
            st.caption(
                f"Lưu ý tham khảo (cảnh báo sớm — ước tính tham khảo quy đổi 12 tháng từ {months_count} tháng dữ liệu): "
                f"~{sim['annualized_estimate']:,} ₫/năm. "
                f"Lũy kế thực tế kỳ đang lọc ({sim['total_commission']:,} ₫) hiện CHƯA vượt ngưỡng {ANNUAL_COMMISSION_THRESHOLD:,} ₫/năm; "
                "nên theo dõi tiến độ hoa hồng các tháng còn lại trong năm dương lịch."
            )
        else:
            st.caption(
                f"Ước tính tham khảo (quy đổi 12 tháng từ {months_count} tháng dữ liệu): "
                f"~{sim['annualized_estimate']:,} ₫/năm (không thay thế số liệu thực tế cuối năm)."
            )

    st.markdown("---")

    # LEGAL FRAMEWORK DETAILS
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Khung Pháp Lý Cho Tiếp Thị Liên Kết")
        st.markdown(
            f"""
            - **{LEGAL_SOURCES['pit_law']} & {LEGAL_SOURCES['official_letter']}:**
              - Áp dụng thuế suất **TNCN {pit_pct}%** đối với thu nhập từ tiếp thị liên kết mang tính kinh doanh của cá nhân.
              - Tách bạch rõ khoản **Tạm khấu trừ TNCN {pit_pct}%** và **Tạm khấu trừ GTGT {vat_pct}%** khi mô phỏng số tiền sàn khấu trừ thực tế trên thị trường (không gộp chung thành thuế TNCN 10%).
            - **{LEGAL_SOURCES['decree_68']} & {LEGAL_SOURCES['decree_141']}:**
              - Quy định ngưỡng doanh thu/hoa hồng tham chiếu theo năm dương lịch là **{ANNUAL_COMMISSION_THRESHOLD:,} đồng/năm (1 tỷ đồng/năm)**.
              - Trường hợp tổng hoa hồng cả năm dương lịch ≤ 1 tỷ đồng, phần thuế sàn đã tạm khấu trừ tại nguồn có thể được bù trừ hoặc hoàn khi thực hiện quyết toán theo quy định.
            - **{LEGAL_SOURCES['ecommerce_law']}:**
              - Quy định quản lý sàn TMĐT, định danh người bán / KOC / livestreamer trên nền tảng kinh tế số.
              - Quy định trách nhiệm của chủ quản sàn giao dịch TMĐT (Shopee, Lazada, TikTok Shop) trong việc:
                1. Khấu trừ, kê khai và nộp thuế thay cho cá nhân kinh doanh / cá nhân làm tiếp thị liên kết trên sàn.
                2. Cung cấp dữ liệu giao dịch định kỳ cho cơ quan thuế qua cổng thông tin điện tử.
                3. Xuất chứng từ khấu trừ thuế điện tử cho cá nhân làm căn cứ đối chiếu và quyết toán thuế cuối năm.
            """
        )

        st.subheader("Các Mốc Quyết Toán & Lưu Ý Thực Tiễn")
        st.markdown(
            """
            - **Ngày 31/03:** Thời điểm thường rà soát chứng từ khấu trừ thuế điện tử do sàn TMĐT cung cấp cho năm trước.
            - **Ngày 30/04:** Mốc tham khảo nộp hồ sơ tự quyết toán thuế TNCN đối với cá nhân có nhiều nguồn thu nhập cần đối chiếu.
            - **Bù trừ / hoàn thuế:** Lưu giữ đầy đủ chứng từ khấu trừ điện tử từ Shopee, Lazada và TikTok Shop để làm căn cứ bù trừ hoặc hoàn thuế nộp thừa trên eTax Mobile khi tổng hoa hồng cả năm ≤ 1 tỷ đồng.
            """
        )

    with col2:
        st.subheader("Quy Định Cộng Đồng & Chống Gian Lận")
        st.markdown(
            f"""
            - **Shopee Affiliate Program:**
              - Nghiêm cấm hành vi tự đặt hàng qua link affiliate của chính mình (Self-referral fraud).
              - Không được dùng các kỹ thuật spam link, cookie stuffing hoặc bid từ khóa nhãn hiệu trái phép.
            - **TikTok Shop Creator/Affiliate:**
              - Bắt buộc gắn nhãn nội dung được tài trợ / liên kết thương mại theo quy định minh bạch thông tin của {LEGAL_SOURCES['ecommerce_law']}.
              - Nghiêm cấm quảng bá sản phẩm không rõ nguồn gốc xuất xứ hoặc thổi phồng công dụng.
            - **Lazada Affiliate Program:**
              - Đảm bảo tuân thủ bản quyền hình ảnh merchant và quy định tỷ lệ hoa hồng từng ngành hàng.
            """
        )

        st.subheader("Khuyến Nghị Quản Lý Tài Chính & Dòng Tiền")
        st.markdown(
            f"""
            1. **Tách biệt dòng tiền:** Mở tài khoản ngân hàng riêng biệt phục vụ thu nhập Affiliate và chi phí quảng cáo.
            2. **Thu thập hóa đơn điện tử hợp lệ:** Yêu cầu hóa đơn GTGT khi chi tiền cho Facebook Ads, Google Ads, TikTok Ads để làm căn cứ đối chiếu chi phí.
            3. **Theo dõi ROI thực sau khấu trừ:** Tính toán hiệu quả dòng tiền trên cơ sở hoa hồng thực nhận sau khi đã trừ tạm khấu trừ TNCN {pit_pct}% và GTGT {vat_pct}%.
            """
        )
