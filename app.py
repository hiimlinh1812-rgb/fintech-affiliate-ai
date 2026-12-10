"""
Fintech Affiliate AI Dashboard - Main Application Entry Point
Based on Academic Report CNDVTC.docx (Banking Academy of Vietnam)
"""

import streamlit as st
import pandas as pd

from services.data_loader import (
    load_affiliate_data,
    trigger_simulation_tick,
    get_month_options_from_data,
)
from dashboard.styles import inject_custom_styles, render_sidebar_brand
from dashboard.overview import render_overview_page
from dashboard.revenue_report import render_revenue_report_page
from dashboard.ai_forecast_page import render_ai_forecast_page
from dashboard.chatbot_page import render_chatbot_page
from dashboard.legal_tax_page import render_legal_tax_page

# Page Configuration
st.set_page_config(
    page_title="Fintech Affiliate AI",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Shared Fintech SaaS Styling (Stripe / Linear inspired)
inject_custom_styles()

NAV_ITEMS = [
    ("Tổng Quan Hiệu Suất", ":material/bar_chart:"),
    ("Báo Cáo Doanh Thu", ":material/monitoring:"),
    ("AI Dự Báo & Tối Ưu", ":material/psychology:"),
    ("Trợ Lý AI Chatbot", ":material/sms:"),
    ("Pháp Lý & Thuế", ":material/balance:"),
]


def _set_nav(target: str) -> None:
    st.session_state["nav_choice"] = target


def main():
    # Nạp dữ liệu gốc trước để sinh danh sách bộ lọc tháng theo dữ liệu thật
    base_df, meta = load_affiliate_data(platform="Tất cả", region="Tất cả", month="Tất cả")
    month_options = get_month_options_from_data(base_df)

    if "nav_choice" not in st.session_state:
        st.session_state["nav_choice"] = NAV_ITEMS[0][0]

    # SIDEBAR SETUP
    with st.sidebar:
        render_sidebar_brand()

        # System connection status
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

        # Simulation Tick Button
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

        platform_filter = st.selectbox(
            "Nền tảng (Platform):",
            options=["Tất cả", "Shopee", "Lazada", "TikTok Shop"],
            index=0
        )

        month_filter = st.selectbox(
            "Tháng (Month):",
            options=month_options,
            index=0
        )

        region_filter = st.selectbox(
            "Khu vực (Region):",
            options=["Tất cả", "Hanoi", "Ho Chi Minh", "Da Nang", "Can Tho", "Hai Phong"],
            index=0
        )

    # FILTER DATA IN MEMORY FROM LOADED DATASET
    filters_dict = {
        "platform": platform_filter,
        "month": month_filter,
        "region": region_filter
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
    elif nav_choice == "Trợ Lý AI Chatbot":
        render_chatbot_page(df, filters_dict)
    elif nav_choice == "Pháp Lý & Thuế":
        render_legal_tax_page(df)


if __name__ == "__main__":
    main()
