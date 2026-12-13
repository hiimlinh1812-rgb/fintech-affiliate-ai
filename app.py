"""
Fintech Affiliate AI Dashboard - Main Application Entry Point
Hybrid Data Source Architecture:
  1. Mô phỏng (6 tháng) - Multi-platform Mock API / Local Cache
  2. Upload Dữ liệu Thật (Excel/CSV) - TikTok Shop Affiliate 48-col Schema Mapper
  3. Live API (AccessTrade) - Real HTTPS Publisher API v1
"""

import importlib
import streamlit as st
import pandas as pd

from services.data_loader import (
    load_affiliate_data,
    trigger_simulation_tick,
    get_month_options_from_data,
    fetch_accesstrade_live_data,
)
from services.connectors.tiktok_uploader import parse_tiktok_affiliate_file
from services.data_cleaner import STANDARD_COLUMNS
from services.analytics import format_region_label
import dashboard.styles as _styles_module
from dashboard.overview import render_overview_page
from dashboard.revenue_report import render_revenue_report_page
from dashboard.ai_forecast_page import render_ai_forecast_page
from dashboard.chatbot_page import render_chatbot_page
from dashboard.legal_tax_page import render_legal_tax_page

# Luôn nạp bản CSS mới nhất khi Streamlit rerun (tránh giữ cache module cũ)
importlib.reload(_styles_module)
inject_custom_styles = _styles_module.inject_custom_styles
render_sidebar_brand = _styles_module.render_sidebar_brand

# Page Configuration
st.set_page_config(
    page_title="Fintech Affiliate AI",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Shared Fintech SaaS Styling (Stripe / Linear inspired)
inject_custom_styles()

DATA_SOURCE_ITEMS = [
    ("Mô phỏng (6 tháng)", ":material/database:"),
    ("Upload Dữ liệu Thật (Excel/CSV)", ":material/upload_file:"),
    ("Live API (AccessTrade)", ":material/cloud_sync:"),
]
DATA_SOURCE_MODES = [item[0] for item in DATA_SOURCE_ITEMS]

NAV_ITEMS = [
    ("Tổng Quan Hiệu Suất", ":material/bar_chart:"),
    ("Báo Cáo Doanh Thu", ":material/monitoring:"),
    ("AI Dự Báo & Tối Ưu", ":material/psychology:"),
    ("Trợ Lý AI Fintech Affiliate", ":material/sms:"),
    ("Pháp Lý & Thuế", ":material/balance:"),
]


def _set_nav(target: str) -> None:
    st.session_state["nav_choice"] = target


def _set_data_source(target: str) -> None:
    st.session_state["data_source_mode"] = target


def main():
    if "nav_choice" not in st.session_state:
        st.session_state["nav_choice"] = NAV_ITEMS[0][0]
    elif st.session_state["nav_choice"] == "Trợ Lý AI Chatbot":
        st.session_state["nav_choice"] = "Trợ Lý AI Fintech Affiliate"
    if "data_source_mode" not in st.session_state:
        st.session_state["data_source_mode"] = DATA_SOURCE_MODES[0]

    base_df = pd.DataFrame(columns=STANDARD_COLUMNS)
    meta = {}
    upload_summary = None
    live_meta = None

    # SIDEBAR SETUP
    with st.sidebar:
        render_sidebar_brand()

        # HYBRID DATA SOURCE SELECTOR (Styled identically to vertical Navigation menu)
        st.subheader("Nguồn Dữ Liệu")
        current_source = st.session_state["data_source_mode"]
        with st.container(key="sidebar_source_group", gap=2):
            for idx, (src_label, src_icon) in enumerate(DATA_SOURCE_ITEMS):
                is_active = current_source == src_label
                btn_key = f"src_btn_active_{idx}" if is_active else f"src_btn_{idx}"
                st.button(
                    src_label,
                    key=btn_key,
                    icon=src_icon,
                    use_container_width=True,
                    on_click=_set_data_source,
                    args=(src_label,),
                )

        data_source = st.session_state["data_source_mode"]

        # MODE 1: MÔ PHỎNG (6 THÁNG)
        if data_source == DATA_SOURCE_MODES[0]:
            base_df, meta = load_affiliate_data(platform="Tất cả", region="Tất cả", month="Tất cả")
            api_online = meta.get("api_connected", False)
            if api_online:
                st.markdown(
                    '<div class="status-badge-online">'
                    '<span class="status-dot-online"></span>'
                    'Mock API Đang Kết Nối (8001)'
                    '</div>',
                    unsafe_allow_html=True
                )
            else:
                st.markdown(
                    '<div class="status-badge-offline">'
                    '<span class="status-dot-offline"></span>'
                    'Chế Độ Mô Phỏng Độc Lập'
                    '</div>',
                    unsafe_allow_html=True
                )

            if st.button(
                "Làm mới / Mô phỏng cập nhật API",
                key="sidebar_refresh_btn",
                icon=":material/refresh:",
                use_container_width=True,
                help="Mô phỏng thay đổi thị trường ngẫu nhiên 1.01-1.05"
            ):
                tick_res = trigger_simulation_tick()
                st.success(f"Đã cập nhật: {tick_res.get('message', 'Thành công')}")
                st.rerun()

        # MODE 2: UPLOAD DỮ LIỆU THẬT (EXCEL/CSV - TIKTOK SHOP)
        elif data_source == DATA_SOURCE_MODES[1]:
            uploaded_file = st.file_uploader(
                "Tải tệp dữ liệu (.xlsx / .csv):",
                type=["xlsx", "csv"],
                key="tiktok_file_uploader",
            )
            extra_ad_cost = st.number_input(
                "Chi phí Ads bổ sung (VNĐ):",
                min_value=0,
                value=0,
                step=100_000,
                key="upload_extra_ad_cost",
                help="Nhập chi phí quảng cáo thực tế (nếu có) để tính Lợi nhuận hoạt động và ROI",
            )

            if uploaded_file is not None:
                try:
                    parsed = parse_tiktok_affiliate_file(
                        uploaded_file,
                        filename=uploaded_file.name,
                        only_settled=True,
                        extra_ad_cost=extra_ad_cost,
                    )
                    base_df = parsed["df"]
                    upload_summary = parsed["summary"]
                    avg_days = upload_summary.get("avg_settlement_days")
                    avg_days_line = (
                        f"<br>QT trung bình: <strong>{avg_days} ngày</strong>"
                        if avg_days is not None
                        else ""
                    )
                    st.markdown(
                        f'<div class="sidebar-source-summary">'
                        f'Đã đọc: <strong>{upload_summary["total_rows"]:,} đơn</strong> '
                        f'({upload_summary["settled_count"]:,} đã QT · {upload_summary["refunded_orders_count"]:,} hoàn)<br>'
                        f'Tổng GMV: <strong>{upload_summary["total_gmv"]:,} ₫</strong><br>'
                        f'Hoa hồng: <strong>{upload_summary["total_commission"]:,} ₫</strong>'
                        f'{avg_days_line}'
                        f'</div>',
                        unsafe_allow_html=True,
                    )
                except Exception as exc:
                    st.error(f"Không thể đọc tệp đã tải lên: {exc}")
            else:
                st.caption("Hỗ trợ tệp báo cáo đối soát (.xlsx / .csv) từ các nền tảng Affiliate (TikTok Shop, Shopee, Lazada...).")

        # MODE 3: LIVE API (ACCESSTRADE)
        else:
            force_sync = st.button(
                "Đồng bộ lại AccessTrade API",
                key="sidebar_refresh_btn",
                icon=":material/sync:",
                use_container_width=True,
                help="Gọi HTTPS trực tiếp tới AccessTrade Publisher API v1",
            )
            if force_sync or "accesstrade_live_cache" not in st.session_state:
                with st.spinner("Đang kết nối AccessTrade API..."):
                    st.session_state["accesstrade_live_cache"] = fetch_accesstrade_live_data(days=90)

            base_df, live_meta = st.session_state["accesstrade_live_cache"]
            if live_meta.get("connected"):
                st.markdown(
                    f'<div class="status-badge-online">'
                    f'<span class="status-dot-online"></span>'
                    f'AccessTrade Live (HTTP {live_meta.get("http_status") or 200} · {live_meta.get("response_time_ms", 0):.0f}ms)'
                    f'</div>',
                    unsafe_allow_html=True,
                )
            else:
                st.markdown(
                    '<div class="status-badge-offline">'
                    '<span class="status-dot-offline"></span>'
                    'AccessTrade Offline / Fallback'
                    '</div>',
                    unsafe_allow_html=True,
                )
            st.caption(
                f"Chiến dịch thật: {live_meta.get('campaigns_count', 0)} · "
                f"Đơn hàng thật: {live_meta.get('transactions_count', 0)}"
            )

        st.markdown("---")

        # Navigation (Modern compact vertical menu matching mockup)
        st.subheader("Điều Hướng")
        current_nav = st.session_state["nav_choice"]
        with st.container(key="sidebar_nav_group", gap=2):
            for idx, (label, icon) in enumerate(NAV_ITEMS):
                is_active = current_nav == label
                btn_key = f"nav_btn_active_{idx}" if is_active else f"nav_btn_{idx}"
                st.button(
                    label,
                    key=btn_key,
                    icon=icon,
                    use_container_width=True,
                    on_click=_set_nav,
                    args=(label,),
                )

        nav_choice = st.session_state["nav_choice"]

        st.markdown("---")

        # Global Filters
        st.subheader("Bộ Lọc Dữ Liệu")

        if data_source == DATA_SOURCE_MODES[0]:
            platform_options = ["Tất cả", "Shopee", "Lazada", "TikTok Shop"]
            region_options = ["Tất cả", "Hanoi", "Ho Chi Minh", "Da Nang", "Can Tho", "Hai Phong"]
        else:
            dynamic_plats = (
                sorted(base_df["platform"].dropna().astype(str).unique().tolist())
                if not base_df.empty and "platform" in base_df.columns
                else []
            )
            dynamic_regions = (
                sorted(base_df["region"].dropna().astype(str).unique().tolist())
                if not base_df.empty and "region" in base_df.columns
                else []
            )
            platform_options = ["Tất cả"] + dynamic_plats
            region_options = ["Tất cả"] + dynamic_regions

        month_options = get_month_options_from_data(base_df)

        platform_filter = st.selectbox(
            "Nền tảng (Platform):",
            options=platform_options,
            index=0
        )

        month_filter = st.selectbox(
            "Tháng (Month):",
            options=month_options,
            index=0
        )

        region_filter = st.selectbox(
            "Khu vực (Region):",
            options=region_options,
            index=0,
            format_func=format_region_label,
        )

    # FILTER DATA IN MEMORY FROM LOADED DATASET
    filters_dict = {
        "platform": platform_filter,
        "month": month_filter,
        "region": region_filter,
        "data_source": data_source,
        "upload_summary": upload_summary,
        "live_accesstrade": live_meta,
    }

    df = base_df.copy()
    if not df.empty:
        if platform_filter not in ["All", "Tất cả"]:
            df = df[df["platform"].str.lower() == platform_filter.lower()]
        if region_filter not in ["All", "Tất cả"]:
            df = df[df["region"].str.lower() == region_filter.lower()]
        if month_filter not in ["All", "Tất cả"]:
            df = df[df["month"] == month_filter]
        df = df.reset_index(drop=True)

    # RENDER VIEW ACCORDING TO NAVIGATION
    if nav_choice == "Tổng Quan Hiệu Suất":
        render_overview_page(df, filters_dict)
    elif nav_choice == "Báo Cáo Doanh Thu":
        render_revenue_report_page(df, filters_dict)
    elif nav_choice == "AI Dự Báo & Tối Ưu":
        render_ai_forecast_page(df, filters_dict)
    elif nav_choice == "Trợ Lý AI Fintech Affiliate":
        render_chatbot_page(df, filters_dict)
    elif nav_choice == "Pháp Lý & Thuế":
        render_legal_tax_page(df)


if __name__ == "__main__":
    main()
