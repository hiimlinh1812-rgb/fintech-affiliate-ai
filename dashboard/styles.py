"""
Shared Fintech SaaS UI/UX Stylesheet (Stripe / Linear inspired).
Pure presentation layer — does not alter any text, labels, formulas, or logic.
"""

import streamlit as st


def _svg_bg(path_markup: str) -> str:
    """Returns a URL-encoded monochrome Lucide-style SVG background data URI."""
    svg = (
        "<svg xmlns='http://www.w3.org/2000/svg' width='18' height='18' "
        "viewBox='0 0 24 24' fill='none' stroke='%2364748B' stroke-width='1.8' "
        f"stroke-linecap='round' stroke-linejoin='round'>{path_markup}</svg>"
    )
    return f'url("data:image/svg+xml;utf8,{svg}")'


# Subtle monochrome top-right KPI icons matching the reference mockup
_KPI_ICONS = {
    "kpi_revenue": _svg_bg("<polyline points='22 7 13.5 15.5 8.5 10.5 2 17'/><polyline points='16 7 22 7 22 13'/>"),
    "kpi_commission": _svg_bg("<circle cx='12' cy='12' r='10'/><path d='M16 8h-6a2 2 0 1 0 0 4h4a2 2 0 1 1 0 4H8'/><path d='M12 18V6'/>"),
    "kpi_ads": _svg_bg("<path d='m3 11 18-5v12L3 14v-3z'/><path d='M11.6 16.8a3 3 0 1 1-5.8-1.6'/>"),
    "kpi_orders": _svg_bg("<circle cx='8' cy='21' r='1'/><circle cx='19' cy='21' r='1'/><path d='M2.05 2.05h2l2.66 12.42a2 2 0 0 0 2 1.58h9.78a2 2 0 0 0 1.95-1.57l1.65-7.43H5.12'/>"),
    "kpi_clicks": _svg_bg("<rect x='6' y='3' width='12' height='18' rx='6'/><path d='M12 7v4'/>"),
    "kpi_cr": _svg_bg("<line x1='19' y1='5' x2='5' y2='19'/><circle cx='6.5' cy='6.5' r='2.5'/><circle cx='17.5' cy='17.5' r='2.5'/>"),
}


def _build_kpi_icon_css() -> str:
    rules = []
    for key, bg_uri in _KPI_ICONS.items():
        rules.append(
            f"""
            .st-key-{key} div[data-testid="stMetric"] {{
                background-image: {bg_uri};
                background-repeat: no-repeat;
                background-position: right 16px top 16px;
                background-size: 17px 17px;
            }}
            .st-key-{key} div[data-testid="stMetricLabel"] {{
                padding-right: 26px;
            }}
            """
        )
    return "\n".join(rules)


def render_sidebar_brand() -> None:
    """Renders minimalist stacked Fintech logo + exact existing title & subtitle."""
    st.markdown(
        """
        <div class="fintech-brand">
            <div class="fintech-logo-mark" aria-hidden="true">
                <svg width="36" height="36" viewBox="0 0 36 36" fill="none" xmlns="http://www.w3.org/2000/svg">
                    <defs>
                        <linearGradient id="fintechHexGrad" x1="4" y1="2" x2="32" y2="34" gradientUnits="userSpaceOnUse">
                            <stop offset="0%" stop-color="#3B82F6"/>
                            <stop offset="100%" stop-color="#4F46E5"/>
                        </linearGradient>
                    </defs>
                    <path d="M18 2.5L31 10V26L18 33.5L5 26V10L18 2.5Z" stroke="url(#fintechHexGrad)" stroke-width="3.2" stroke-linejoin="round"/>
                    <path d="M12.5 13H22.5M12.5 13V24M12.5 18.5H20" stroke="url(#fintechHexGrad)" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>
                    <circle cx="23.5" cy="22.5" r="2.1" fill="#3B82F6"/>
                </svg>
            </div>
            <div class="fintech-brand-title">Fintech Affiliate AI</div>
            <div class="fintech-brand-caption">Nền tảng phân tích &amp; tối ưu chiến dịch cá nhân</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def inject_custom_styles() -> None:
    """Injects unified Stripe/Linear-inspired Fintech SaaS CSS across all pages."""
    kpi_icon_css = _build_kpi_icon_css()

    st.markdown(
        f"""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

        /* === GLOBAL BASE & TYPOGRAPHY === */
        html, body, [class*="css"], .stApp {{
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            color: #0F172A;
        }}

        [data-testid="stAppViewContainer"],
        .stApp,
        .main {{
            background-color: #F8FAFC !important;
        }}

        [data-testid="stHeader"] {{
            background-color: rgba(248, 250, 252, 0.9) !important;
            border-bottom: 1px solid #EEF2F6;
            backdrop-filter: blur(8px);
        }}

        /* Compact balanced top spacing in main content area */
        .main .block-container,
        [data-testid="stMainBlockContainer"] {{
            padding-top: 1.6rem !important;
            padding-bottom: 2.5rem !important;
            max-width: 1400px;
        }}

        h1, h2, h3 {{
            color: #0F172A !important;
            letter-spacing: -0.025em;
            font-weight: 700 !important;
        }}

        h2 {{
            font-size: 1.72rem !important;
            margin-top: 0 !important;
            margin-bottom: 1rem !important;
        }}

        h3 {{
            font-size: 1.08rem !important;
            font-weight: 600 !important;
        }}

        p, .stCaption, [data-testid="stCaptionContainer"] {{
            color: #64748B;
        }}

        hr {{
            border-color: #E2E8F0 !important;
            margin: 1rem 0 !important;
        }}

        /* === SIDEBAR === */
        [data-testid="stSidebar"] {{
            background-color: #F4F7FA !important;
            border-right: 1px solid #E2E8F0 !important;
        }}

        [data-testid="stSidebar"] > div:first-child {{
            padding-top: 1rem;
        }}

        [data-testid="stSidebar"] h3,
        [data-testid="stSidebar"] [data-testid="stHeading"] h3 {{
            font-size: 0.98rem !important;
            font-weight: 700 !important;
            text-transform: none !important;
            letter-spacing: -0.015em !important;
            color: #0F172A !important;
            margin-top: 0.15rem !important;
            margin-bottom: 0.45rem !important;
            padding: 0 !important;
        }}

        /* Stacked Brand Header */
        .fintech-brand {{
            padding-bottom: 0.65rem;
        }}
        .fintech-logo-mark {{
            margin-bottom: 10px;
            line-height: 0;
        }}
        .fintech-brand-title {{
            font-size: 1.28rem;
            font-weight: 700;
            color: #0F172A;
            letter-spacing: -0.025em;
            line-height: 1.25;
            margin-bottom: 4px;
        }}
        .fintech-brand-caption {{
            font-size: 0.8rem;
            color: #64748B;
            line-height: 1.45;
        }}

        /* Status Pill Badges */
        .status-badge-online,
        .status-badge-offline {{
            display: inline-flex;
            align-items: center;
            gap: 7px;
            padding: 6px 12px;
            border-radius: 999px;
            font-size: 0.76rem;
            font-weight: 600;
            line-height: 1.2;
            margin-bottom: 8px;
        }}
        .status-badge-online {{
            background-color: #DCFCE7;
            color: #15803D;
            border: 1px solid #BBF7D0;
        }}
        .status-badge-offline {{
            background-color: #FEF9C3;
            color: #854D0E;
            border: 1px solid #FDE047;
        }}
        .status-dot-online,
        .status-dot-offline {{
            width: 7px;
            height: 7px;
            border-radius: 50%;
            flex-shrink: 0;
        }}
        .status-dot-online {{
            background-color: #22C55E;
            box-shadow: 0 0 0 2px rgba(34, 197, 94, 0.22);
        }}
        .status-dot-offline {{
            background-color: #CA8A04;
            box-shadow: 0 0 0 2px rgba(202, 138, 4, 0.22);
        }}

        /* Sidebar Refresh Button */
        .st-key-sidebar_refresh_btn button {{
            background-color: #FFFFFF !important;
            color: #0F172A !important;
            border: 1px solid #CBD5E1 !important;
            border-radius: 8px !important;
            font-size: 0.82rem !important;
            font-weight: 500 !important;
            padding: 0.48rem 0.75rem !important;
            box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04) !important;
            transition: all 0.15s ease !important;
        }}
        .st-key-sidebar_refresh_btn button:hover {{
            background-color: #F8FAFC !important;
            border-color: #94A3B8 !important;
            box-shadow: 0 2px 5px rgba(15, 23, 42, 0.07) !important;
        }}

        /* Sidebar Vertical Navigation Menu — tight, left-aligned, exact mockup match */
        .st-key-sidebar_nav_group,
        .st-key-sidebar_nav_group > div,
        .st-key-sidebar_nav_group [data-testid="stVerticalBlock"] {{
            gap: 2px !important;
            overflow: visible !important;
        }}
        .st-key-sidebar_nav_group [data-testid="stElementContainer"],
        .st-key-sidebar_nav_group [data-testid="stButton"] {{
            margin: 0 !important;
            padding: 0 !important;
            overflow: visible !important;
        }}
        [data-testid="stSidebar"] .st-key-sidebar_nav_group [data-testid="stButton"] button,
        [data-testid="stSidebar"] .st-key-sidebar_nav_group [data-testid="stBaseButton-secondary"] {{
            position: relative !important;
            display: flex !important;
            justify-content: flex-start !important;
            align-items: center !important;
            width: 100% !important;
            min-height: 38px !important;
            height: 38px !important;
            padding: 0 12px !important;
            text-align: left !important;
            background-color: transparent !important;
            color: #334155 !important;
            border: none !important;
            border-radius: 8px !important;
            font-size: 0.87rem !important;
            font-weight: 500 !important;
            box-shadow: none !important;
            transition: background-color 0.14s ease, color 0.14s ease !important;
        }}
        [data-testid="stSidebar"] .st-key-sidebar_nav_group [data-testid="stButton"] button > div,
        [data-testid="stSidebar"] .st-key-sidebar_nav_group [data-testid="stButton"] button > div > div {{
            display: flex !important;
            justify-content: flex-start !important;
            align-items: center !important;
            width: 100% !important;
            gap: 10px !important;
            margin: 0 !important;
            text-align: left !important;
        }}
        [data-testid="stSidebar"] .st-key-sidebar_nav_group [data-testid="stButton"] button p {{
            text-align: left !important;
            margin: 0 !important;
            font-size: 0.87rem !important;
            font-weight: inherit !important;
            color: inherit !important;
        }}
        [data-testid="stSidebar"] .st-key-sidebar_nav_group [data-testid="stButton"] button [data-testid="stIconMaterial"] {{
            color: #475569 !important;
            font-size: 1.15rem !important;
        }}
        [data-testid="stSidebar"] .st-key-sidebar_nav_group [data-testid="stButton"] button:hover {{
            background-color: rgba(15, 23, 42, 0.05) !important;
            color: #0F172A !important;
            border: none !important;
        }}
        [data-testid="stSidebar"] [class*="st-key-nav_btn_active_"] [data-testid="stButton"] button,
        [data-testid="stSidebar"] [class*="st-key-nav_btn_active_"] [data-testid="stButton"] button:hover {{
            background-color: #EBF3FF !important;
            color: #1E3A8A !important;
            font-weight: 600 !important;
            border: none !important;
            box-shadow: none !important;
        }}
        [data-testid="stSidebar"] [class*="st-key-nav_btn_active_"] [data-testid="stButton"] button::before {{
            content: "" !important;
            position: absolute !important;
            left: -12px !important;
            top: 50% !important;
            transform: translateY(-50%) !important;
            width: 4px !important;
            height: 26px !important;
            border-radius: 999px !important;
            background-color: #2563EB !important;
        }}
        [data-testid="stSidebar"] [class*="st-key-nav_btn_active_"] [data-testid="stButton"] button p {{
            color: #1E3A8A !important;
            font-weight: 600 !important;
        }}
        [data-testid="stSidebar"] [class*="st-key-nav_btn_active_"] [data-testid="stButton"] button [data-testid="stIconMaterial"] {{
            color: #1D4ED8 !important;
        }}

        /* === SELECTBOX, INPUTS & BUTTONS (GLOBAL) === */
        [data-testid="stSelectbox"] div[data-baseweb="select"] > div,
        [data-testid="stTextInput"] input {{
            background-color: #FFFFFF !important;
            border: 1px solid #CBD5E1 !important;
            border-radius: 8px !important;
            color: #0F172A !important;
            font-size: 0.88rem !important;
            transition: border-color 0.15s ease, box-shadow 0.15s ease !important;
        }}
        [data-testid="stSelectbox"] div[data-baseweb="select"] > div:hover,
        [data-testid="stTextInput"] input:hover {{
            border-color: #94A3B8 !important;
        }}
        [data-testid="stSelectbox"] div[data-baseweb="select"] > div:focus-within,
        [data-testid="stTextInput"] input:focus {{
            border-color: #2563EB !important;
            box-shadow: 0 0 0 2px rgba(37, 99, 235, 0.12) !important;
        }}
        [data-testid="stSelectbox"] label p,
        [data-testid="stTextInput"] label p {{
            font-size: 0.82rem !important;
            font-weight: 500 !important;
            color: #475569 !important;
        }}

        /* General Secondary & Download Buttons */
        [data-testid="stDownloadButton"] button,
        .main button[kind="secondary"] {{
            background-color: #FFFFFF !important;
            color: #0F172A !important;
            border: 1px solid #CBD5E1 !important;
            border-radius: 8px !important;
            font-weight: 500 !important;
            box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04) !important;
            transition: all 0.15s ease !important;
        }}
        [data-testid="stDownloadButton"] button:hover,
        .main button[kind="secondary"]:hover {{
            background-color: #F8FAFC !important;
            border-color: #2563EB !important;
            color: #2563EB !important;
        }}

        /* === KPI METRIC CARDS === */
        [class*="st-key-kpi_"],
        [class*="st-key-kpi_"] > div,
        [class*="st-key-kpi_"] [data-testid="stElementContainer"] {{
            height: 100% !important;
        }}

        div[data-testid="stMetric"] {{
            background-color: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-radius: 12px;
            padding: 16px 14px;
            min-height: 118px;
            height: 100%;
            box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
            display: flex;
            flex-direction: column;
            justify-content: flex-start;
            gap: 4px;
            transition: transform 0.15s ease, box-shadow 0.15s ease, border-color 0.15s ease;
        }}

        /* Compact Row 2 KPI cards (no delta badges) */
        .st-key-kpi_ads div[data-testid="stMetric"],
        .st-key-kpi_orders div[data-testid="stMetric"],
        .st-key-kpi_clicks div[data-testid="stMetric"],
        .st-key-kpi_cr div[data-testid="stMetric"] {{
            min-height: 90px;
        }}

        div[data-testid="stMetric"]:hover {{
            transform: translateY(-2px);
            box-shadow: 0 6px 16px rgba(15, 23, 42, 0.06);
            border-color: #CBD5E1;
        }}

        div[data-testid="stMetricLabel"] {{
            font-size: 0.84rem !important;
            color: #475569 !important;
            font-weight: 500 !important;
            line-height: 1.35 !important;
        }}
        div[data-testid="stMetricLabel"] p {{
            font-size: 0.84rem !important;
            color: #475569 !important;
            font-weight: 500 !important;
        }}

        div[data-testid="stMetricValue"],
        div[data-testid="stMetricValue"] *,
        div[data-testid="stMetricValue"] [data-testid="stMarkdownContainer"],
        div[data-testid="stMetricValue"] [data-testid="stMarkdownContainer"] p {{
            font-size: clamp(0.95rem, 1.18vw, 1.22rem) !important;
            font-weight: 700 !important;
            color: #0F172A !important;
            font-variant-numeric: tabular-nums !important;
            letter-spacing: -0.025em !important;
            line-height: 1.3 !important;
            margin-top: 2px;
            overflow: visible !important;
            text-overflow: clip !important;
            white-space: normal !important;
            word-break: keep-all !important;
            max-width: none !important;
        }}

        /* Pill Delta Badge */
        div[data-testid="stMetricDelta"] {{
            background-color: #DCFCE7;
            color: #15803D !important;
            border-radius: 999px;
            padding: 3px 10px;
            font-size: 0.74rem !important;
            font-weight: 600 !important;
            font-variant-numeric: tabular-nums !important;
            width: fit-content;
            margin-top: 6px;
        }}
        div[data-testid="stMetricDelta"] svg {{
            width: 13px;
            height: 13px;
        }}
        div[data-testid="stMetricDelta"]:has([data-testid="stMetricDeltaIcon-Down"]),
        div[data-testid="stMetricDelta"][style*="rgb(255, 43, 43)"],
        div[data-testid="stMetricDelta"][style*="rgb(189, 64, 67)"],
        div[data-testid="stMetricDelta"][style*="rgb(125, 53, 59)"] {{
            background-color: #FEE2E2 !important;
            color: #B91C1C !important;
        }}

        /* Equal-height grid rows & clean vertical spacers */
        [data-testid="stHorizontalBlock"] {{
            align-items: stretch;
        }}
        .kpi-row-spacer {{
            height: 14px;
        }}
        .section-spacer {{
            height: 18px;
        }}

        {kpi_icon_css}

        /* === WHITE CARD CONTAINERS (CHARTS, TABLES, PANELS) — Streamlit 1.66 compatible === */
        [class*="st-key-chart_card_"],
        [class*="st-key-card_"],
        [data-testid="stVerticalBlockBorderWrapper"] {{
            background-color: #FFFFFF !important;
            border: 1px solid #E2E8F0 !important;
            border-radius: 12px !important;
            padding: 20px 22px !important;
            box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04) !important;
        }}

        /* Remove double inner border if Streamlit adds one inside keyed bordered container */
        [class*="st-key-chart_card_"] > div,
        [class*="st-key-card_"] > div {{
            border: none !important;
            box-shadow: none !important;
        }}

        .chart-card-title {{
            font-size: 1.05rem;
            font-weight: 700;
            color: #0F172A;
            letter-spacing: -0.015em;
            margin: 0 0 8px 0;
            line-height: 1.35;
        }}

        /* Custom 3-Column Donut Legend matching reference mockup */
        .donut-legend-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(115px, 1fr));
            gap: 10px 14px;
            margin-top: 4px;
            padding-top: 8px;
            border-top: 1px solid #F1F5F9;
        }}
        .donut-legend-item {{
            display: flex;
            align-items: flex-start;
            gap: 8px;
        }}
        .donut-legend-swatch {{
            width: 10px;
            height: 10px;
            border-radius: 3px;
            margin-top: 4px;
            flex-shrink: 0;
        }}
        .donut-legend-name {{
            font-size: 0.82rem;
            font-weight: 600;
            color: #0F172A;
            line-height: 1.25;
        }}
        .donut-legend-meta {{
            font-size: 0.76rem;
            color: #64748B;
            font-variant-numeric: tabular-nums;
            line-height: 1.35;
            margin-top: 1px;
        }}

        /* === DATAFRAMES & ALERTS === */
        [data-testid="stDataFrame"] {{
            border: 1px solid #E2E8F0;
            border-radius: 10px;
            overflow: hidden;
            font-variant-numeric: tabular-nums;
            background-color: #FFFFFF;
        }}

        [data-testid="stAlert"] {{
            border-radius: 10px !important;
            border-width: 1px !important;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )
