"""
Legal & Tax Information Page
Provides Fintech SaaS tax simulation, 1B VND/year threshold progress monitor,
and structured 3-tab legal/cashflow/platform guidelines aligned with
config/tax_config.py (Law 109/2025/QH15, Law 122/2025/QH15,
Decrees 68 & 141/2026/ND-CP, and Official Letter 7403/CT-TMDT).
"""

from html import escape
import streamlit as st
import pandas as pd

from config.tax_config import (
    PIT_WITHHOLDING_RATE,
    VAT_WITHHOLDING_RATE,
    ANNUAL_COMMISSION_THRESHOLD,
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


def _format_deduction_vnd(amount: int) -> str:
    """Formats a withholding deduction with a clear leading '-' sign when > 0."""
    return f"-{amount:,} ₫" if amount > 0 else "0 ₫"


def render_legal_tax_page(df: pd.DataFrame = None, *args, **kwargs):
    """Renders Fintech SaaS tax simulation, threshold progress card, and 3-tab legal hub."""
    if df is None:
        try:
            from services.data_loader import load_affiliate_data
            df, _ = load_affiliate_data()
        except Exception:
            df = pd.DataFrame()

    total_commission = (
        float(df["commission"].sum())
        if (df is not None and not df.empty and "commission" in df.columns)
        else 0.0
    )
    months_count = _count_months_in_df(df)
    sim = compute_tax_simulation(total_commission=total_commission, months_count=months_count)

    pit_pct = int(round(PIT_WITHHOLDING_RATE * 100))
    vat_pct = int(round(VAT_WITHHOLDING_RATE * 100))
    net_ratio = (
        (sim["net_commission"] / sim["total_commission"] * 100.0)
        if sim["total_commission"] > 0
        else 0.0
    )
    scope_value = f"{months_count} tháng" if months_count > 0 else "Chưa có dữ liệu"

    # 1. COMPACT HEADER & CONTEXT CHIPS
    st.markdown("## Hỗ Trợ Pháp Lý & Cảnh Báo Thuế TNCN")
    st.markdown(
        '<div class="tax-context-bar">'
        f'<span class="tax-chip"><span class="tax-chip-dot"></span>Kỳ đang lọc: <strong>{escape(scope_value)}</strong></span>'
        '<span class="tax-chip">Cơ sở tính: <strong>Tổng Hoa Hồng (commission)</strong></span>'
        '<span class="tax-chip">Ngưỡng miễn thuế: <strong>1 tỷ ₫/năm</strong></span>'
        '</div>',
        unsafe_allow_html=True,
    )

    # 2. 4 TAX KPI CARDS (1x4 equal-height grid with visual hierarchy)
    kpi_html = (
        '<div class="tax-kpi-grid">'
        # Card 1: Gross Commission
        '<div class="tax-kpi-card" title="Tổng hoa hồng affiliate (commission) trong kỳ đang lọc — cơ sở tính thuế và so sánh ngưỡng">'
        '<div class="tax-kpi-label">Tổng Hoa Hồng Nhận Được</div>'
        f'<div class="tax-kpi-value">{sim["total_commission"]:,} ₫</div>'
        '<div class="tax-kpi-sub">Thu nhập hoa hồng chịu rà soát</div>'
        '</div>'
        # Card 2: PIT Withholding (-5%)
        f'<div class="tax-kpi-card" title="Tạm khấu trừ {pit_pct}% thuế TNCN theo {escape(LEGAL_SOURCES["pit_law"])} và {escape(LEGAL_SOURCES["official_letter"])}">'
        f'<div class="tax-kpi-label">Tạm khấu trừ TNCN ({pit_pct}%)</div>'
        f'<div class="tax-kpi-value is-deduct">{_format_deduction_vnd(sim["pit_withheld"])}</div>'
        '<div class="tax-kpi-sub is-deduct">Khấu trừ tại nguồn</div>'
        '</div>'
        # Card 3: VAT Withholding (-5%)
        f'<div class="tax-kpi-card" title="Tạm khấu trừ {vat_pct}% thuế GTGT tách riêng phần sàn khấu trừ thực tế trên thị trường">'
        f'<div class="tax-kpi-label">Tạm khấu trừ GTGT ({vat_pct}%)</div>'
        f'<div class="tax-kpi-value is-deduct">{_format_deduction_vnd(sim["vat_withheld"])}</div>'
        '<div class="tax-kpi-sub is-deduct">Khấu trừ tại nguồn</div>'
        '</div>'
        # Card 4: Net Commission (Highlighted)
        '<div class="tax-kpi-card is-net" title="Hoa hồng thực nhận = Tổng Hoa Hồng - Tạm khấu trừ TNCN 5% - Tạm khấu trừ GTGT 5%">'
        '<div class="tax-kpi-label">Hoa Hồng Thực Nhận</div>'
        f'<div class="tax-kpi-value is-net">{sim["net_commission"]:,} ₫</div>'
        f'<div class="tax-kpi-sub is-net-pill">Sau trừ TNCN {pit_pct}% &amp; GTGT {vat_pct}% ({net_ratio:.0f}%)</div>'
        '</div>'
        '</div>'
    )
    st.markdown(kpi_html, unsafe_allow_html=True)

    # 3. ANNUAL THRESHOLD ALERT CARD (1B VND/YEAR) + HORIZONTAL PROGRESS BAR
    pct_of_threshold = (
        (sim["total_commission"] / ANNUAL_COMMISSION_THRESHOLD * 100.0)
        if ANNUAL_COMMISSION_THRESHOLD > 0
        else 0.0
    )
    fill_width = min(100.0, max(0.0, pct_of_threshold))
    exceeded = bool(sim["exceeds_threshold"])
    state_cls = "is-exceeded" if exceeded else "is-safe"
    pill_text = "ĐÃ VƯỢT NGƯỠNG 1 TỶ/NĂM" if exceeded else "TRONG NGƯỠNG MIỄN THUẾ"

    if exceeded:
        diff_amount = sim["total_commission"] - ANNUAL_COMMISSION_THRESHOLD
        pct_detail = f"{pct_of_threshold:.1f}% ngưỡng năm (vượt {diff_amount:,} ₫)"
        action_body = (
            f"Tổng hoa hồng lũy kế kỳ đang lọc ({escape(scope_value)}) đạt "
            f"<strong>{sim['total_commission']:,} ₫</strong>, đã vượt ngưỡng "
            f"<strong>{ANNUAL_COMMISSION_THRESHOLD:,} ₫/năm</strong> theo "
            f"{escape(LEGAL_SOURCES['decree_141'])}. "
            "<strong>Hành động cần làm:</strong> Tổng hợp đầy đủ chứng từ khấu trừ thuế điện tử từ các sàn "
            "(Shopee, Lazada, TikTok Shop) để thực hiện <strong>rà soát và quyết toán thuế TNCN cuối năm</strong> trước mốc 30/04."
        )
    else:
        remain_amount = ANNUAL_COMMISSION_THRESHOLD - sim["total_commission"]
        pct_detail = f"{pct_of_threshold:.1f}% ngưỡng năm (còn cách {remain_amount:,} ₫)"
        action_body = (
            f"Tổng hoa hồng lũy kế kỳ đang lọc ({escape(scope_value)}) là "
            f"<strong>{sim['total_commission']:,} ₫</strong>, hiện <strong>chưa vượt</strong> ngưỡng "
            f"<strong>{ANNUAL_COMMISSION_THRESHOLD:,} ₫/năm</strong> theo "
            f"{escape(LEGAL_SOURCES['decree_141'])}. "
            f"Các sàn TMĐT đang tạm khấu trừ riêng TNCN {pit_pct}% và GTGT {vat_pct}% tại nguồn; "
            "hãy lưu giữ đầy đủ chứng từ khấu trừ điện tử gửi từ các sàn để đối chiếu cuối năm."
        )

    refund_note = (
        f"<div><strong>Bù trừ / hoàn thuế:</strong> Nếu tổng hoa hồng cả năm dương lịch "
        f"&le; <strong>{ANNUAL_COMMISSION_THRESHOLD:,} ₫ (1 tỷ đồng/năm)</strong>, "
        f"phần thuế đã tạm khấu trừ (TNCN {pit_pct}% &amp; GTGT {vat_pct}%) có thể được bù trừ hoặc hoàn khi quyết toán trên eTax Mobile.</div>"
    )

    # Annualized 12-month reference note (strictly shown ONLY when months_count >= 3; never triggers exceeded alert)
    annualized_html = ""
    if sim["annualized_estimate"] is not None:
        if sim["early_warning"]:
            annualized_html = (
                '<div class="tax-annualized-note is-early">'
                f'<div><strong>Lưu ý tham khảo (cảnh báo sớm — ước tính quy đổi 12 tháng từ {months_count} tháng):</strong> '
                f'~<strong>{sim["annualized_estimate"]:,} ₫/năm</strong>. '
                f'Lũy kế thực tế kỳ đang lọc ({sim["total_commission"]:,} ₫) hiện chưa vượt ngưỡng 1 tỷ đồng/năm; '
                'nên theo dõi tiến độ hoa hồng các tháng còn lại trong năm dương lịch.</div>'
                '</div>'
            )
        else:
            annualized_html = (
                '<div class="tax-annualized-note">'
                f'<div><strong>Ước tính tham khảo (quy đổi 12 tháng từ {months_count} tháng):</strong> '
                f'~<strong>{sim["annualized_estimate"]:,} ₫/năm</strong> '
                '(chỉ mang tính tham khảo, không thay thế số liệu thực tế cuối năm).</div>'
                '</div>'
            )

    threshold_card_html = (
        f'<div class="tax-threshold-card {state_cls}">'
        '<div class="tax-threshold-head">'
        '<div class="tax-threshold-title">Theo Dõi Ngưỡng Miễn Thuế Năm Dương Lịch (1 Tỷ Đồng/Năm)</div>'
        f'<span class="tax-status-pill {state_cls}">{pill_text}</span>'
        '</div>'
        '<div class="tax-progress-row">'
        f'<span class="tax-progress-scale">{sim["total_commission"]:,} ₫ / {ANNUAL_COMMISSION_THRESHOLD:,} ₫</span>'
        f'<span class="tax-progress-pct {state_cls}">{pct_detail}</span>'
        '</div>'
        '<div class="tax-progress-track">'
        f'<div class="tax-progress-fill {state_cls}" style="width: {fill_width:.1f}%;"></div>'
        '</div>'
        f'<div class="tax-threshold-body">{action_body}</div>'
        '<div class="tax-threshold-meta">'
        f'{refund_note}'
        f'{annualized_html}'
        '</div>'
        '</div>'
    )
    st.markdown(threshold_card_html, unsafe_allow_html=True)

    # 4. STRUCTURED 3-TAB LEGAL & COMPLIANCE HUB
    tab_legal, tab_milestones, tab_platforms = st.tabs([
        "Khung Pháp Lý 2026",
        "Mốc Quyết Toán & Dòng Tiền",
        "Quy Định Sàn & Chống Gian Lận",
    ])

    # TAB 1: Khung Pháp Lý 2026 (3 equal-height white cards)
    with tab_legal:
        tab1_html = (
            '<div class="tax-card-grid-3">'
            # Card 1
            '<div class="tax-info-card">'
            '<span class="tax-card-tag">Thuế suất &amp; Khấu trừ</span>'
            '<div class="tax-card-heading">Luật Thuế TNCN 109/2025/QH15 &amp; CV 7403/CT-TMĐT</div>'
            '<ul class="tax-card-list">'
            f'<li>Căn cứ <strong>{escape(LEGAL_SOURCES["pit_law"])}</strong> và <strong>{escape(LEGAL_SOURCES["official_letter"])}</strong>.</li>'
            f'<li>Áp dụng thuế suất <strong>TNCN {pit_pct}%</strong> đối với thu nhập từ tiếp thị liên kết mang tính kinh doanh của cá nhân.</li>'
            f'<li>Tách bạch rõ khoản <strong>Tạm khấu trừ TNCN {pit_pct}%</strong> và <strong>Tạm khấu trừ GTGT {vat_pct}%</strong> theo thực tế sàn khấu trừ (không gộp thành thuế TNCN 10%).</li>'
            '</ul>'
            '</div>'
            # Card 2
            '<div class="tax-info-card">'
            '<span class="tax-card-tag">Ngưỡng miễn thuế</span>'
            '<div class="tax-card-heading">Nghị định 68 &amp; 141/2026/NĐ-CP</div>'
            '<ul class="tax-card-list">'
            f'<li>Căn cứ <strong>{escape(LEGAL_SOURCES["decree_68"])}</strong> và <strong>{escape(LEGAL_SOURCES["decree_141"])}</strong>.</li>'
            f'<li>Ngưỡng doanh thu/hoa hồng tham chiếu theo năm dương lịch là <strong>{ANNUAL_COMMISSION_THRESHOLD:,} ₫/năm (1 tỷ đồng/năm)</strong>, tính trên Tổng Hoa Hồng.</li>'
            '<li>Nếu tổng hoa hồng cả năm dương lịch <strong>&le; 1 tỷ đồng</strong>, phần thuế sàn đã tạm khấu trừ tại nguồn có thể được <strong>bù trừ hoặc hoàn</strong> khi quyết toán.</li>'
            '</ul>'
            '</div>'
            # Card 3
            '<div class="tax-info-card">'
            '<span class="tax-card-tag">Trách nhiệm sàn TMĐT</span>'
            '<div class="tax-card-heading">Luật TMĐT 122/2025/QH15</div>'
            '<ul class="tax-card-list">'
            '<li>Quy định quản lý sàn giao dịch TMĐT và định danh người bán / KOC / livestreamer trên nền tảng kinh tế số.</li>'
            '<li><strong>3 trách nhiệm của chủ quản sàn</strong> (Shopee, Lazada, TikTok Shop):'
            '<br>1. Khấu trừ, kê khai và nộp thuế thay cá nhân làm Affiliate.'
            '<br>2. Cung cấp dữ liệu giao dịch định kỳ cho cơ quan thuế.'
            '<br>3. Xuất chứng từ khấu trừ thuế điện tử làm căn cứ quyết toán cuối năm.</li>'
            '</ul>'
            '</div>'
            '</div>'
        )
        st.markdown(tab1_html, unsafe_allow_html=True)

    # TAB 2: Mốc Quyết Toán & Dòng Tiền (2 columns, ratio 1 : 1.3)
    with tab_milestones:
        m_left, m_right = st.columns([1, 1.3])
        with m_left:
            milestones_html = (
                '<div class="tax-info-card">'
                '<span class="tax-card-tag">Lịch tuân thủ</span>'
                '<div class="tax-card-heading">Các Mốc Thời Gian Quan Trọng</div>'
                '<div class="tax-milestone-item">'
                '<div class="tax-date-badge"><span>Hạn</span>31/03</div>'
                '<div>'
                '<div class="tax-item-title">Rà soát chứng từ khấu trừ điện tử</div>'
                '<div class="tax-item-desc">Kiểm tra, tải đầy đủ chứng từ khấu trừ thuế điện tử do Shopee, Lazada và TikTok Shop cấp cho năm tài chính trước.</div>'
                '</div>'
                '</div>'
                '<div class="tax-milestone-item">'
                '<div class="tax-date-badge is-secondary"><span>Hạn</span>30/04</div>'
                '<div>'
                '<div class="tax-item-title">Mốc nộp hồ sơ tự quyết toán thuế TNCN</div>'
                '<div class="tax-item-desc">Nộp hồ sơ quyết toán cho cá nhân có thu nhập từ nhiều sàn; thực hiện bù trừ hoặc hoàn thuế nộp thừa trên <strong>eTax Mobile</strong> nếu cả năm &le; 1 tỷ đồng.</div>'
                '</div>'
                '</div>'
                '</div>'
            )
            st.markdown(milestones_html, unsafe_allow_html=True)

        with m_right:
            cashflow_html = (
                '<div class="tax-info-card">'
                '<span class="tax-card-tag">Quản trị cá nhân</span>'
                '<div class="tax-card-heading">Khuyến Nghị Quản Lý Dòng Tiền</div>'
                '<div class="tax-step-item">'
                '<div class="tax-step-num">01</div>'
                '<div>'
                '<div class="tax-item-title">Tách biệt tài khoản ngân hàng</div>'
                '<div class="tax-item-desc">Mở tài khoản ngân hàng riêng cho thu nhập hoa hồng Affiliate và chi phí quảng cáo để minh bạch dòng tiền và dễ đối soát cuối năm.</div>'
                '</div>'
                '</div>'
                '<div class="tax-step-item">'
                '<div class="tax-step-num">02</div>'
                '<div>'
                '<div class="tax-item-title">Thu thập hóa đơn VAT (GTGT) chi phí Ads</div>'
                '<div class="tax-item-desc">Yêu cầu xuất hóa đơn điện tử hợp lệ khi thanh toán Facebook Ads, Google Ads, TikTok Ads làm căn cứ đối chiếu chi phí hoạt động.</div>'
                '</div>'
                '</div>'
                '<div class="tax-step-item">'
                '<div class="tax-step-num">03</div>'
                '<div>'
                '<div class="tax-item-title">Theo dõi ROI thực sau khấu trừ thuế</div>'
                f'<div class="tax-item-desc">Đánh giá hiệu quả thực nhận dựa trên phần hoa hồng còn lại sau khi đã tạm khấu trừ TNCN {pit_pct}% và GTGT {vat_pct}%.</div>'
                '</div>'
                '</div>'
                '</div>'
            )
            st.markdown(cashflow_html, unsafe_allow_html=True)

    # TAB 3: Quy Định Sàn & Chống Gian Lận (3 equal-height brand-accented cards)
    with tab_platforms:
        tab3_html = (
            '<div class="tax-card-grid-3">'
            # Shopee
            '<div class="tax-info-card brand-shopee">'
            '<span class="tax-card-tag" style="background:#FFF1ED; color:#C2410C;">Shopee</span>'
            '<div class="tax-card-heading">Shopee Affiliate Program</div>'
            '<ul class="tax-card-list">'
            '<li>Nghiêm cấm hành vi tự đặt hàng qua liên kết affiliate của chính mình (Self-referral fraud).</li>'
            '<li>Không sử dụng các kỹ thuật spam link, cookie stuffing hoặc chạy đấu thầu từ khóa thương hiệu trái phép.</li>'
            '</ul>'
            '</div>'
            # TikTok Shop
            '<div class="tax-info-card brand-tiktok">'
            '<span class="tax-card-tag" style="background:#ECFEFF; color:#0E7490;">TikTok Shop</span>'
            '<div class="tax-card-heading">TikTok Shop Creator</div>'
            '<ul class="tax-card-list">'
            f'<li>Bắt buộc gắn nhãn nội dung được tài trợ / liên kết thương mại theo quy định minh bạch của <strong>{escape(LEGAL_SOURCES["ecommerce_law"])}</strong>.</li>'
            '<li>Nghiêm cấm quảng bá sản phẩm không rõ nguồn gốc xuất xứ hoặc thổi phồng công dụng.</li>'
            '</ul>'
            '</div>'
            # Lazada
            '<div class="tax-info-card brand-lazada">'
            '<span class="tax-card-tag" style="background:#EFF6FF; color:#10327A;">Lazada</span>'
            '<div class="tax-card-heading">Lazada Affiliate Program</div>'
            '<ul class="tax-card-list">'
            '<li>Đảm bảo tuân thủ bản quyền hình ảnh, nội dung của merchant và nhà bán hàng.</li>'
            '<li>Tuân thủ chính sách đối soát và biểu tỷ lệ hoa hồng áp dụng theo từng ngành hàng trên sàn.</li>'
            '</ul>'
            '</div>'
            '</div>'
        )
        st.markdown(tab3_html, unsafe_allow_html=True)

    # 5. SUBTLE NEUTRAL FOOTER DISCLAIMER STRIP (No duplicate yellow box)
    disclaimer_html = (
        '<div class="tax-disclaimer-strip">'
        '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
        '<circle cx="12" cy="12" r="10"/>'
        '<line x1="12" y1="16" x2="12" y2="12"/>'
        '<line x1="12" y1="8" x2="12.01" y2="8"/>'
        '</svg>'
        f'<div><strong>Miễn trừ trách nhiệm:</strong> {escape(SIMULATION_DISCLAIMER)}</div>'
        '</div>'
    )
    st.markdown(disclaimer_html, unsafe_allow_html=True)
