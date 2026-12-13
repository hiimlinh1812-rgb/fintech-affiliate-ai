"""
Interactive Plotly Charts Module
Implements Bar, Pie, Line, and Combo charts as specified in report CNDVTC.docx (Section 9, 3.1.4).
Clean modern Fintech SaaS styling with Vietnamese number/currency formatting.
"""

from html import escape
from typing import Optional
import plotly.graph_objects as go
import pandas as pd


FINTECH_COLORS = {
    "Shopee": "#F95022",
    "Lazada": "#10327A",
    "TikTok Shop": "#0E7490",
    "Primary": "#2563EB",
    "Accent": "#10B981",
    "Warning": "#F59E0B",
    "Danger": "#EF4444",
    "Palette": ["#2563EB", "#10B981", "#8B5CF6", "#F59E0B", "#EC4899", "#0E7490"]
}

_FONT_FAMILY = "Inter, -apple-system, BlinkMacSystemFont, Segoe UI, Roboto, sans-serif"
_GRID_COLOR = "#E2E8F0"
_TEXT_PRIMARY = "#0F172A"
_TEXT_SECONDARY = "#64748B"


def format_currency_vnd(val: float) -> str:
    """Formats numeric value to VND currency string."""
    return f"{int(val):,} ₫"


def format_compact_vnd(val: float) -> str:
    """Formats large VND values concisely (B / M / K) matching chart axis scale."""
    abs_val = abs(val)
    sign = "-" if val < 0 else ""
    if abs_val >= 1_000_000_000:
        return f"{sign}{abs_val / 1_000_000_000:.2f}B ₫"
    if abs_val >= 1_000_000:
        return f"{sign}{abs_val / 1_000_000:.1f}M ₫"
    if abs_val >= 1_000:
        return f"{sign}{abs_val / 1_000:.0f}K ₫"
    return f"{int(val):,} ₫"


def render_donut_legend_html(platform_df: pd.DataFrame, metric: str = "revenue") -> str:
    """Builds a clean 3-column HTML legend with platform swatch, percentage, and compact value."""
    if platform_df is None or platform_df.empty or metric not in platform_df.columns:
        return ""

    total_val = float(platform_df[metric].sum())
    items_html = []
    for idx, row in platform_df.iterrows():
        platform = str(row["platform"])
        val = float(row[metric])
        pct = (val / total_val * 100.0) if total_val > 0 else 0.0
        color = FINTECH_COLORS.get(platform, FINTECH_COLORS["Palette"][idx % len(FINTECH_COLORS["Palette"])])
        items_html.append(
            f'<div class="donut-legend-item">'
            f'<span class="donut-legend-swatch" style="background-color:{color};"></span>'
            f'<div>'
            f'<div class="donut-legend-name">{escape(platform)}</div>'
            f'<div class="donut-legend-meta">{pct:.1f}% ({format_compact_vnd(val)})</div>'
            f'</div>'
            f'</div>'
        )
    return f'<div class="donut-legend-grid">{"".join(items_html)}</div>'


def create_platform_bar_chart(
    platform_df: pd.DataFrame,
    metric: str = "revenue",
    title: Optional[str] = None,
    show_title: bool = True,
) -> go.Figure:
    """
    Bar Chart: Doanh thu hoặc Hoa hồng theo từng sàn thương mại điện tử.
    """
    if platform_df.empty:
        fig = go.Figure()
        fig.add_annotation(text="Không có dữ liệu", showarrow=False, font=dict(size=14, family=_FONT_FAMILY, color=_TEXT_SECONDARY))
        fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", height=340)
        return fig

    metric_label = {
        "revenue": "Tổng Doanh Thu (GMV)",
        "commission": "Tổng Hoa Hồng",
        "profit": "Lợi Nhuận Hoạt Động (Trước Thuế)",
        "ad_cost": "Chi Phí Quảng Cáo"
    }.get(metric, "Giá trị")

    color_seq = [FINTECH_COLORS.get(p, FINTECH_COLORS["Primary"]) for p in platform_df["platform"]]
    values = [float(v) for v in platform_df[metric]]
    max_val = max(values) if values else 0.0
    min_val = min(values) if values else 0.0

    # Place crisp white labels inside the top of tall bars; fall back outside for tiny/negative bars
    text_positions = [
        "inside" if (max_val > 0 and v >= max_val * 0.15) else "outside"
        for v in values
    ]
    text_colors = [
        "#FFFFFF" if pos == "inside" else _TEXT_PRIMARY
        for pos in text_positions
    ]

    fig = go.Figure(
        data=[
            go.Bar(
                x=platform_df["platform"],
                y=platform_df[metric],
                text=[format_currency_vnd(v) for v in values],
                textposition=text_positions,
                insidetextanchor="end",
                constraintext="inside",
                cliponaxis=False,
                textfont=dict(color=text_colors, size=11.5, family=_FONT_FAMILY),
                width=0.62,
                marker=dict(
                    color=color_seq,
                    cornerradius=6,
                    line=dict(width=0),
                ),
                hovertemplate="<b>%{x}</b><br>" + f"{metric_label}: " + "%{y:,.0f} ₫<extra></extra>"
            )
        ]
    )

    yaxis_cfg = dict(
        title=dict(text="Số tiền (VND)", font=dict(size=11.5, color=_TEXT_SECONDARY)),
        gridcolor=_GRID_COLOR,
        gridwidth=1,
        zeroline=True,
        zerolinecolor=_GRID_COLOR,
        zerolinewidth=1,
        showline=False,
        tickfont=dict(size=11, color=_TEXT_SECONDARY),
    )
    if max_val > 0 and min_val >= 0:
        yaxis_cfg["range"] = [0, max_val * 1.1]

    fig.update_layout(
        title=dict(
            text=title or f"So sánh {metric_label} theo Nền Tảng",
            font=dict(size=15, color=_TEXT_PRIMARY, family=_FONT_FAMILY),
            x=0,
        ) if show_title else None,
        xaxis=dict(
            title=None,
            showgrid=False,
            zeroline=False,
            showline=False,
            tickfont=dict(size=12, color="#334155", family=_FONT_FAMILY),
        ),
        yaxis=yaxis_cfg,
        font=dict(family=_FONT_FAMILY, color=_TEXT_PRIMARY),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        template="plotly_white",
        height=330,
        margin=dict(l=46, r=16, t=44 if show_title else 14, b=32),
        hoverlabel=dict(bgcolor="#0F172A", font_color="#FFFFFF", font_family=_FONT_FAMILY, bordercolor="#0F172A", namelength=-1),
    )
    return fig


def create_top_products_bar_chart(products_df: pd.DataFrame, metric: str = "revenue", top_n: int = 8) -> go.Figure:
    """
    Bar Chart: Top sản phẩm theo Doanh thu / Hoa hồng / ROI.
    """
    if products_df.empty:
        fig = go.Figure()
        fig.add_annotation(text="Không có dữ liệu", showarrow=False, font=dict(size=14, family=_FONT_FAMILY, color=_TEXT_SECONDARY))
        fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", height=400)
        return fig

    df_plot = products_df.head(top_n).sort_values(by=metric, ascending=True)

    metric_name = "Doanh Thu" if metric == "revenue" else ("Hoa Hồng" if metric == "commission" else "ROI")
    text_values = [f"{v:.2f}x" if metric == "roi" else format_currency_vnd(v) for v in df_plot[metric]]

    fig = go.Figure(
        go.Bar(
            x=df_plot[metric],
            y=df_plot["product_name"].apply(lambda n: n[:28] + "..." if len(n) > 28 else n),
            orientation="h",
            text=text_values,
            textposition="auto",
            marker=dict(color="#2563EB", cornerradius=6, line=dict(width=0)),
            hovertemplate="<b>%{y}</b><br>" + f"{metric_name}: " + "%{x}<extra></extra>"
        )
    )

    fig.update_layout(
        title=dict(text=f"Top {top_n} Sản Phẩm Có {metric_name} Cao Nhất", font=dict(size=15, color=_TEXT_PRIMARY, family=_FONT_FAMILY), x=0),
        xaxis=dict(title=metric_name, gridcolor=_GRID_COLOR, zeroline=False, showline=False, tickfont=dict(size=11, color=_TEXT_SECONDARY)),
        yaxis=dict(title="", showgrid=False, showline=False, tickfont=dict(size=11.5, color="#334155")),
        font=dict(family=_FONT_FAMILY, color=_TEXT_PRIMARY),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        template="plotly_white",
        height=400,
        margin=dict(l=40, r=40, t=48, b=40),
        hoverlabel=dict(bgcolor="#0F172A", font_color="#FFFFFF", font_family=_FONT_FAMILY, bordercolor="#0F172A", namelength=-1),
    )
    return fig


def create_platform_pie_chart(
    platform_df: pd.DataFrame,
    metric: str = "revenue",
    title: Optional[str] = None,
    show_title: bool = True,
    show_legend: bool = True,
) -> go.Figure:
    """
    Pie Chart: Phân bổ tỷ trọng Doanh thu hoặc Hoa hồng giữa các sàn (Shopee, Lazada, TikTok Shop).
    """
    if platform_df.empty:
        fig = go.Figure()
        fig.add_annotation(text="Không có dữ liệu", showarrow=False, font=dict(size=14, family=_FONT_FAMILY, color=_TEXT_SECONDARY))
        fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", height=275)
        return fig

    metric_label = "Doanh thu" if metric == "revenue" else "Hoa hồng"
    center_label = "Tổng GMV" if metric == "revenue" else "Tổng Hoa hồng"
    colors = [
        FINTECH_COLORS.get(p, FINTECH_COLORS["Palette"][i % len(FINTECH_COLORS["Palette"])])
        for i, p in enumerate(platform_df["platform"])
    ]

    total_val = float(platform_df[metric].sum())
    legend_labels = []
    for p, v in zip(platform_df["platform"], platform_df[metric]):
        pct = (float(v) / total_val * 100.0) if total_val > 0 else 0.0
        legend_labels.append(f"{p} ({pct:.1f}% · {format_compact_vnd(float(v))})")

    fig = go.Figure(
        data=[
            go.Pie(
                labels=legend_labels,
                values=platform_df[metric],
                customdata=platform_df["platform"],
                hole=0.56,
                sort=False,
                direction="clockwise",
                marker=dict(
                    colors=colors,
                    line=dict(color="#FFFFFF", width=2.5),
                ),
                textinfo="percent",
                textposition="inside",
                insidetextorientation="horizontal",
                textfont=dict(color="#FFFFFF", size=12, family=_FONT_FAMILY),
                hovertemplate="<b>%{customdata}</b><br>" + f"{metric_label}: " + "%{value:,.0f} ₫ (%{percent})<extra></extra>"
            )
        ]
    )

    fig.update_layout(
        title=dict(
            text=title or f"Phân Bổ Tỷ Trọng {metric_label} Theo Sàn",
            font=dict(size=15, color=_TEXT_PRIMARY, family=_FONT_FAMILY),
            x=0,
        ) if show_title else None,
        annotations=[
            dict(
                text=(
                    f"<span style='font-size:11.5px; color:#64748B;'>{center_label}</span>"
                    f"<br><b style='font-size:18px; color:#0F172A;'>{format_compact_vnd(total_val)}</b>"
                ),
                x=0.5,
                y=0.5,
                font=dict(family=_FONT_FAMILY),
                showarrow=False,
                align="center",
            )
        ],
        showlegend=show_legend,
        font=dict(family=_FONT_FAMILY, color=_TEXT_PRIMARY),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        template="plotly_white",
        height=270 if not show_legend else 350,
        margin=dict(l=12, r=12, t=44 if show_title else 10, b=10 if not show_legend else 60),
        legend=dict(
            orientation="h",
            yanchor="top",
            y=-0.06,
            xanchor="center",
            x=0.5,
            font=dict(size=11.5, color="#334155", family=_FONT_FAMILY),
            bgcolor="rgba(0,0,0,0)",
        ),
        hoverlabel=dict(bgcolor="#0F172A", font_color="#FFFFFF", font_family=_FONT_FAMILY, bordercolor="#0F172A", namelength=-1),
    )
    return fig


def create_revenue_trend_line_chart(month_df: pd.DataFrame) -> go.Figure:
    """
    Line Chart: Xu hướng Doanh thu và Hoa hồng theo thời gian (Hình 1 & 5 trong CNDVTC.docx).
    """
    if month_df.empty:
        fig = go.Figure()
        fig.add_annotation(text="Không có dữ liệu", showarrow=False, font=dict(size=14, family=_FONT_FAMILY, color=_TEXT_SECONDARY))
        fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", height=360)
        return fig

    fig = go.Figure()

    # Revenue Line
    fig.add_trace(
        go.Scatter(
            x=month_df["month"],
            y=month_df["revenue"],
            mode="lines+markers",
            name="Doanh thu (GMV)",
            line=dict(color="#2563EB", width=2.8),
            marker=dict(size=7, symbol="circle"),
            hovertemplate="<b>Tháng %{x}</b><br>Doanh thu: %{y:,.0f} ₫<extra></extra>"
        )
    )

    # Commission Line
    if "commission" in month_df.columns:
        fig.add_trace(
            go.Scatter(
                x=month_df["month"],
                y=month_df["commission"],
                mode="lines+markers",
                name="Hoa hồng",
                line=dict(color="#10B981", width=2.4, dash="dot"),
                marker=dict(size=6.5, symbol="diamond"),
                hovertemplate="<b>Tháng %{x}</b><br>Hoa hồng: %{y:,.0f} ₫<extra></extra>"
            )
        )

    # Ad cost
    if "ad_cost" in month_df.columns:
        fig.add_trace(
            go.Scatter(
                x=month_df["month"],
                y=month_df["ad_cost"],
                mode="lines+markers",
                name="Chi phí Ads",
                line=dict(color="#EF4444", width=2, dash="dash"),
                marker=dict(size=6, symbol="x"),
                hovertemplate="<b>Tháng %{x}</b><br>Chi phí Ads: %{y:,.0f} ₫<extra></extra>"
            )
        )

    fig.update_layout(
        title=dict(text="Xu Hướng Doanh Số và Hoa Hồng Theo Thời Gian", font=dict(size=15, color=_TEXT_PRIMARY, family=_FONT_FAMILY), x=0),
        xaxis=dict(
            title=dict(text="Tháng", standoff=10, font=dict(size=11.5, color=_TEXT_SECONDARY)),
            showgrid=False,
            zeroline=False,
            showline=False,
            tickfont=dict(size=11.5, color="#334155"),
        ),
        yaxis=dict(title=dict(text="Số tiền (VND)", font=dict(size=11.5, color=_TEXT_SECONDARY)), gridcolor=_GRID_COLOR, zeroline=False, showline=False, tickfont=dict(size=11, color=_TEXT_SECONDARY)),
        font=dict(family=_FONT_FAMILY, color=_TEXT_PRIMARY),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        template="plotly_white",
        height=390,
        hovermode="x unified",
        margin=dict(l=48, r=24, t=48, b=84),
        legend=dict(orientation="h", yanchor="top", y=-0.26, xanchor="center", x=0.5, font=dict(size=11.5, color="#334155")),
        hoverlabel=dict(bgcolor="#0F172A", font_color="#FFFFFF", font_family=_FONT_FAMILY, bordercolor="#0F172A", namelength=-1),
    )
    return fig


def create_combo_revenue_profit_chart(month_df: pd.DataFrame) -> go.Figure:
    """
    Combo Bar & Line Chart: Doanh thu (Bar) và Lợi nhuận gộp/ROI (Line) theo thời gian.
    Matches Hình 5 trong CNDVTC.docx.
    """
    if month_df.empty:
        fig = go.Figure()
        fig.add_annotation(text="Không có dữ liệu", showarrow=False, font=dict(size=14, family=_FONT_FAMILY, color=_TEXT_SECONDARY))
        fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", height=370)
        return fig

    fig = go.Figure()

    # Bar: Doanh thu
    fig.add_trace(
        go.Bar(
            x=month_df["month"],
            y=month_df["revenue"],
            name="Doanh thu (GMV)",
            marker=dict(color="#93C5FD", cornerradius=6, line=dict(width=0)),
            hovertemplate="Doanh thu: %{y:,.0f} ₫<extra></extra>"
        )
    )

    # Bar: Lợi nhuận
    fig.add_trace(
        go.Bar(
            x=month_df["month"],
            y=month_df["profit"],
            name="Lợi Nhuận Hoạt Động (Trước Thuế)",
            marker=dict(color="#10B981", cornerradius=6, line=dict(width=0)),
            hovertemplate="Lợi nhuận hoạt động (trước thuế): %{y:,.0f} ₫<extra></extra>"
        )
    )

    # Line: ROI on secondary axis
    if "roi" in month_df.columns:
        fig.add_trace(
            go.Scatter(
                x=month_df["month"],
                y=month_df["roi"],
                name="ROI",
                yaxis="y2",
                mode="lines+markers",
                line=dict(color="#F59E0B", width=2.8),
                marker=dict(size=7.5),
                hovertemplate="ROI: %{y:.2f}x<extra></extra>"
            )
        )

    fig.update_layout(
        title=dict(text="Doanh Số và Lợi Nhuận Theo Thời Gian (Line & Bar)", font=dict(size=15, color=_TEXT_PRIMARY, family=_FONT_FAMILY), x=0),
        xaxis=dict(
            title=dict(text="Tháng", standoff=10, font=dict(size=11.5, color=_TEXT_SECONDARY)),
            showgrid=False,
            zeroline=False,
            showline=False,
            tickfont=dict(size=11.5, color="#334155"),
        ),
        yaxis=dict(title=dict(text="Số tiền (VND)", font=dict(size=11.5, color=_TEXT_SECONDARY)), gridcolor=_GRID_COLOR, zeroline=False, showline=False, tickfont=dict(size=11, color=_TEXT_SECONDARY)),
        yaxis2=dict(
            title=dict(text="ROI (Hệ số)", font=dict(size=11.5, color=_TEXT_SECONDARY)),
            overlaying="y",
            side="right",
            showgrid=False,
            zeroline=False,
            showline=False,
            tickfont=dict(size=11, color=_TEXT_SECONDARY),
        ),
        font=dict(family=_FONT_FAMILY, color=_TEXT_PRIMARY),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        barmode="group",
        template="plotly_white",
        height=390,
        margin=dict(l=48, r=48, t=48, b=84),
        legend=dict(orientation="h", yanchor="top", y=-0.26, xanchor="center", x=0.5, font=dict(size=11.5, color="#334155")),
        hoverlabel=dict(bgcolor="#0F172A", font_color="#FFFFFF", font_family=_FONT_FAMILY, bordercolor="#0F172A", namelength=-1),
    )
    return fig
