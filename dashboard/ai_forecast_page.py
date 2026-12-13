"""
AI Forecast & Campaign Optimization Page
Implements Linear Regression forecasting, model evaluation (MAE/RMSE),
and rule-based strategic recommendations.
Complies with Section 13, 14, 17 of requirements.
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go

from services.analytics import aggregate_by_month, aggregate_by_platform
from services.recommendation import generate_recommendations
from ai.linear_regression import train_and_forecast_monthly_revenue
from dashboard.charts import format_currency_vnd


def render_ai_forecast_page(df: pd.DataFrame, filters: dict):
    """Renders the AI Forecast and Campaign Optimization Page."""
    st.markdown("## AI Dự Báo Doanh Thu & Gợi Ý Tối Ưu Chiến Dịch")
    #st.caption("Ứng dụng Hồi quy tuyến tính & Hệ luật chuyên gia")

    if df.empty:
        st.warning("Không có dữ liệu để thực hiện dự báo. Vui lòng mở rộng bộ lọc.")
        return

    month_summary = aggregate_by_month(df)
    platform_summary = aggregate_by_platform(df)

    # GỘP DỰ BÁO VÀ ĐỀ XUẤT TỐI ƯU CHIẾN DỊCH
    st.markdown("### Dự Báo Doanh Thu & Đề Xuất Tối Ưu Chiến Dịch")

    forecast_result = train_and_forecast_monthly_revenue(month_summary)

    if not forecast_result["success"]:
        n_months = len(month_summary)
        st.info(
            f"Cần tối thiểu 3 tháng dữ liệu lịch sử để huấn luyện mô hình Hồi quy tuyến tính "
            f"(hiện có {n_months} tháng). Hãy chuyển sang chế độ Mô phỏng (6 tháng) để xem đầy đủ đồ thị dự báo AI."
        )
    else:
        # Display forecast KPI highlights
        next_month = forecast_result["next_month"]
        fc_val = forecast_result["forecast_value"]
        delta_val = forecast_result["monthly_trend_delta"]
        mae = forecast_result["mae"]
        rmse = forecast_result["rmse"]
        r2 = forecast_result["r2"]

        f1, f2, f3, f4 = st.columns(4)
        with f1:
            st.metric(
                label=f"Dự Báo Doanh Thu ({next_month})",
                value=format_currency_vnd(fc_val),
                delta=f"{'+' if delta_val > 0 else ''}{int(delta_val):,} ₫/tháng",
                help="Giá trị dự báo ngoại suy tuyến tính cho tháng kế tiếp"
            )
        with f2:
            st.metric(
                label="Hệ Số Xác Định R²",
                value=f"{r2:.4f}",
                help="Mức độ phù hợp của đường hồi quy tuyến tính với dữ liệu lịch sử"
            )
        with f3:
            st.metric(
                label="Sai Số Tuyệt Đối (MAE)",
                value=format_currency_vnd(mae),
                help="Mean Absolute Error thực tế giữa giá trị quan sát và đường khớp"
            )
        with f4:
            st.metric(
                label="Căn Bậc Hai Sai Số (RMSE)",
                value=format_currency_vnd(rmse),
                help="Root Mean Squared Error thực tế trên tập huấn luyện"
            )

        st.markdown('<div class="section-spacer"></div>', unsafe_allow_html=True)

        # Plot Historical vs Fitted vs Forecast inside white card with safe margins (zero clipping/overlap)
        hist_df = forecast_result["history_df"]
        fig_fc = go.Figure()

        # Actual Historical Line
        fig_fc.add_trace(
            go.Scatter(
                x=hist_df["month"],
                y=hist_df["revenue"],
                mode="lines+markers",
                name="Doanh thu thực tế lịch sử",
                line=dict(color="#2563EB", width=3),
                marker=dict(size=8, symbol="circle"),
                hovertemplate="<b>Tháng %{x}</b><br>Thực tế: %{y:,.0f} ₫<extra></extra>"
            )
        )

        # Fitted Regression Line
        fig_fc.add_trace(
            go.Scatter(
                x=hist_df["month"],
                y=hist_df["fitted_revenue"],
                mode="lines",
                name="Đường khớp hồi quy (Fitted Line)",
                line=dict(color="#10B981", width=2.2, dash="dash"),
                hovertemplate="Khớp tuyến tính: %{y:,.0f} ₫<extra></extra>"
            )
        )

        # Forecasted Next Month Point
        fig_fc.add_trace(
            go.Scatter(
                x=[next_month],
                y=[fc_val],
                mode="markers+text",
                name=f"Dự báo {next_month}",
                text=[format_currency_vnd(fc_val)],
                textposition="top left",
                cliponaxis=False,
                textfont=dict(color="#0F172A", size=12, family="Inter, sans-serif"),
                marker=dict(color="#EF4444", size=14, symbol="star"),
                hovertemplate=f"<b>Dự báo {next_month}</b>: " + "%{y:,.0f} ₫<extra></extra>"
            )
        )

        # Connect last historical to forecast with a dotted projection line
        fig_fc.add_trace(
            go.Scatter(
                x=[hist_df.iloc[-1]["month"], next_month],
                y=[hist_df.iloc[-1]["fitted_revenue"], fc_val],
                mode="lines",
                name="Khoảng ngoại suy dự báo",
                line=dict(color="#EF4444", width=2, dash="dot"),
                showlegend=False
            )
        )

        max_y = max(
            float(hist_df["revenue"].max()) if not hist_df.empty else 0.0,
            float(hist_df["fitted_revenue"].max()) if not hist_df.empty else 0.0,
            float(fc_val or 0.0),
        )
        y_range = [0, max_y * 1.22] if max_y > 0 else None

        fig_fc.update_layout(
            title=dict(
                text=f"Đồ Thị Hồi Quy Tuyến Tính & Dự Báo Doanh Thu Tháng {next_month}",
                font=dict(size=15, color="#0F172A", family="Inter, sans-serif"),
                x=0,
            ),
            xaxis=dict(
                title=dict(text="Thời gian (Tháng)", standoff=10, font=dict(size=11.5, color="#64748B")),
                showgrid=False,
                zeroline=False,
                showline=False,
                tickfont=dict(size=11.5, color="#334155"),
            ),
            yaxis=dict(
                title=dict(text="Doanh thu (VND)", font=dict(size=11.5, color="#64748B")),
                range=y_range,
                gridcolor="#E2E8F0",
                zeroline=False,
                showline=False,
                tickfont=dict(size=11, color="#64748B"),
            ),
            font=dict(family="Inter, sans-serif", color="#0F172A"),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            template="plotly_white",
            height=430,
            hovermode="x unified",
            margin=dict(l=52, r=40, t=52, b=86),
            legend=dict(orientation="h", yanchor="top", y=-0.24, xanchor="center", x=0.5, font=dict(size=11.5, color="#334155")),
            hoverlabel=dict(bgcolor="#0F172A", font_color="#FFFFFF", bordercolor="#0F172A"),
        )
        with st.container(key="chart_card_forecast"):
            st.plotly_chart(fig_fc, use_container_width=True, config={"displayModeBar": False})

    st.markdown("---")

    # ĐỀ XUẤT TỐI ƯU HÓA CHIẾN DỊCH & PHÂN BỔ NGÂN SÁCH (Được gộp liền mạch)
    st.markdown("### Đề Xuất Tối Ưu Hóa & Phân Bổ Ngân Sách")
    st.caption("Các đề xuất tự động được tính toán dựa trên quy tắc nghiệp vụ ROI, CR và chi phí quảng cáo")

    recommendations = generate_recommendations(df, platform_summary, month_summary)

    for rec in recommendations:
        box_type = rec.get("type", "info")
        title = rec.get("title", "")
        desc = rec.get("description", "")
        tag = rec.get("tag", "CHIẾN DỊCH")

        if box_type == "success":
            st.success(f"**[{tag}] {title}**\n\n{desc}")
        elif box_type == "warning":
            st.warning(f"**[{tag}] {title}**\n\n{desc}")
        else:
            st.info(f"**[{tag}] {title}**\n\n{desc}")
