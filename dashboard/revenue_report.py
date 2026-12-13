"""
Revenue Report Page & Export Center
Displays monthly and platform summaries, financial charts, and handles Excel & PDF exports.
Complies with Section 11 of requirements and Chapter 3 (Demo Báo cáo doanh số) of CNDVTC.docx.
"""

from datetime import datetime
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from services.analytics import aggregate_by_platform, aggregate_by_month, aggregate_by_category
from services.reporting import export_to_excel, export_to_pdf
from dashboard.charts import (
    create_platform_bar_chart,
    create_platform_pie_chart,
    create_revenue_trend_line_chart,
    format_currency_vnd,
    render_donut_legend_html,
    FINTECH_COLORS
)


def render_revenue_report_page(df: pd.DataFrame, filters: dict):
    """Renders dedicated Revenue Report page with Excel and PDF download triggers."""
    st.markdown("## Báo Cáo Doanh Thu & Hiệu Quả Đa Kênh")
    #st.caption("Báo cáo định kỳ phân bổ doanh số, hoa hồng và lợi nhuận hoạt động (trước thuế) cá nhân")

    if df.empty:
        st.warning("Không có dữ liệu để lập báo cáo với bộ lọc hiện tại.")
        return

    platform_summary = aggregate_by_platform(df)
    month_summary = aggregate_by_month(df)
    cat_summary = aggregate_by_category(df)

    # 1. EXPORT ACTION BUTTONS
    st.markdown("### Xuất Báo Cáo Định Dạng Chuẩn")
    data_source = (filters or {}).get("data_source", "Mô phỏng (6 tháng)")
    exp_col1, exp_col2 = st.columns(2)

    with exp_col1:
        excel_bytes = export_to_excel(df, platform_summary, month_summary, filters)
        st.download_button(
            label="Tải Báo Cáo Excel (.xlsx)",
            data=excel_bytes,
            file_name=f"Bao_Cao_Affiliate_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True
        )

    with exp_col2:
        pdf_bytes = export_to_pdf(
            df,
            platform_summary,
            filters,
            data_source=data_source,
        )
        st.download_button(
            label="Tải Báo Cáo PDF (.pdf)",
            data=pdf_bytes,
            file_name=f"Bao_Cao_Affiliate_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf",
            mime="application/pdf",
            use_container_width=True
        )

    st.markdown("---")

    # TỔNG HỢP THEO THÁNG
    st.subheader("Bảng Tổng Hợp Doanh Thu Theo Tháng")
    if not month_summary.empty:
        month_display = month_summary.copy()
        month_display["Doanh Thu (GMV)"] = month_display["revenue"].apply(format_currency_vnd)
        month_display["Hoa Hồng"] = month_display["commission"].apply(format_currency_vnd)
        month_display["Chi Phí Ads"] = month_display["ad_cost"].apply(format_currency_vnd)
        month_display["Lợi Nhuận Hoạt Động (Trước Thuế)"] = month_display["profit"].apply(format_currency_vnd)
        month_display["ROI"] = month_display["roi"].apply(lambda x: f"{x:.2f}x")
        month_display["Tăng Trưởng Doanh Thu"] = month_display["revenue_growth_%"].apply(lambda x: f"{x:+.1f}%")

        st.dataframe(
            month_display[["month", "Doanh Thu (GMV)", "Hoa Hồng", "Chi Phí Ads", "Lợi Nhuận Hoạt Động (Trước Thuế)", "ROI", "Tăng Trưởng Doanh Thu"]].rename(
                columns={"month": "Tháng"}
            ),
            use_container_width=True,
            hide_index=True
        )
    else:
        st.write("Không có dữ liệu theo tháng.")

    # TỔNG HỢP THEO PLATFORM
    st.subheader("Bảng So Sánh Hiệu Quả Các Nền Tảng")
    if not platform_summary.empty:
        plat_display = platform_summary.copy()
        plat_display["Doanh Thu (GMV)"] = plat_display["revenue"].apply(format_currency_vnd)
        plat_display["Hoa Hồng Nhận"] = plat_display["commission"].apply(format_currency_vnd)
        plat_display["Chi Phí Ads"] = plat_display["ad_cost"].apply(format_currency_vnd)
        plat_display["Lợi Nhuận Hoạt Động (Trước Thuế)"] = plat_display["profit"].apply(format_currency_vnd)
        plat_display["ROI"] = plat_display["roi"].apply(lambda x: f"{x:.2f}x")
        plat_display["CR (%)"] = plat_display.apply(
            lambda r: f"{r['cr']:.2f}%" if r.get("clicks", 0) > 0 else "N/A",
            axis=1,
        )

        st.dataframe(
            plat_display[["platform", "Doanh Thu (GMV)", "Hoa Hồng Nhận", "Chi Phí Ads", "Lợi Nhuận Hoạt Động (Trước Thuế)", "ROI", "CR (%)"]].rename(
                columns={"platform": "Nền Tảng"}
            ),
            use_container_width=True,
            hide_index=True
        )

    st.markdown("---")

    # BIỂU ĐỒ BÁO CÁO
    st.subheader("Biểu Đồ Phân Tích Chuyên Sâu")
    b_col1, b_col2 = st.columns(2)

    with b_col1:
        with st.container(key="chart_card_report_pie"):
            st.markdown(
                '<div class="chart-card-title">Phân Bổ Doanh Thu Theo Sàn TMĐT</div>',
                unsafe_allow_html=True,
            )
            fig_pie = create_platform_pie_chart(
                platform_summary,
                metric="revenue",
                show_title=False,
                show_legend=False,
            )
            st.plotly_chart(fig_pie, use_container_width=True, config={"displayModeBar": False})
            st.markdown(
                render_donut_legend_html(platform_summary, metric="revenue"),
                unsafe_allow_html=True,
            )

    with b_col2:
        with st.container(key="chart_card_report_bar"):
            st.markdown(
                '<div class="chart-card-title">So Sánh Lợi Nhuận Hoạt Động (Trước Thuế) Giữa Các Sàn</div>',
                unsafe_allow_html=True,
            )
            fig_profit_bar = create_platform_bar_chart(
                platform_summary,
                metric="profit",
                show_title=False,
            )
            st.plotly_chart(fig_profit_bar, use_container_width=True, config={"displayModeBar": False})

    st.markdown('<div class="section-spacer"></div>', unsafe_allow_html=True)

    with st.container(key="chart_card_report_trend"):
        fig_trend = create_revenue_trend_line_chart(month_summary)
        st.plotly_chart(fig_trend, use_container_width=True, config={"displayModeBar": False})
