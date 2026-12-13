"""
Shared Fintech SaaS UI/UX Stylesheet (Stripe / Linear inspired).
Dark Navy Sidebar (#0F172A -> #1E293B) paired with crisp light main workspace (#F8FAFC).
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
            .st-key-{key} [data-testid="stMetricLabel"] {{
                padding-right: 26px;
            }}
            """
        )
    return "\n".join(rules)


def render_sidebar_brand() -> None:
    """Renders minimalist stacked Fintech logo + exact existing title & subtitle for dark navy sidebar."""
    st.markdown(
        """
        <div class="fintech-brand">
            <div class="fintech-logo-mark" aria-hidden="true">
                <svg width="36" height="36" viewBox="0 0 36 36" fill="none" xmlns="http://www.w3.org/2000/svg">
                    <defs>
                        <linearGradient id="fintechHexGrad" x1="4" y1="2" x2="32" y2="34" gradientUnits="userSpaceOnUse">
                            <stop offset="0%" stop-color="#60A5FA"/>
                            <stop offset="100%" stop-color="#3B82F6"/>
                        </linearGradient>
                    </defs>
                    <path d="M18 2.5L31 10V26L18 33.5L5 26V10L18 2.5Z" stroke="url(#fintechHexGrad)" stroke-width="3.2" stroke-linejoin="round"/>
                    <path d="M12.5 13H22.5M12.5 13V24M12.5 18.5H20" stroke="url(#fintechHexGrad)" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>
                    <circle cx="23.5" cy="22.5" r="2.2" fill="#60A5FA"/>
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

        /* === GLOBAL BASE & LIGHT MAIN WORKSPACE === */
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

        /* Hide redundant Streamlit chrome (Deploy button, MainMenu, Footer) */
        [data-testid="stAppDeployButton"],
        .stAppDeployButton,
        #MainMenu,
        footer {{
            display: none !important;
            visibility: hidden !important;
        }}

        /* Compact balanced top spacing in main content area */
        .main .block-container,
        [data-testid="stMainBlockContainer"] {{
            padding-top: 1.6rem !important;
            padding-bottom: 2.5rem !important;
            max-width: 1400px;
        }}

        .main h1, .main h2, .main h3,
        [data-testid="stMain"] h1, [data-testid="stMain"] h2, [data-testid="stMain"] h3 {{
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

        /* =========================================================
           DARK NAVY FINTECH SIDEBAR (#0F172A -> #1E293B)
           ========================================================= */
        section[data-testid="stSidebar"] {{
            background: linear-gradient(180deg, #0F172A 0%, #1E293B 100%) !important;
            border-right: 1px solid #1E293B !important;
        }}

        section[data-testid="stSidebar"] > div:first-child {{
            padding-top: 0 !important;
        }}

        section[data-testid="stSidebar"] div[data-testid="stSidebarHeader"] {{
            height: auto !important;
            min-height: 0 !important;
            padding: 0.55rem 1rem 0 1rem !important;
            margin-bottom: 0 !important;
        }}

        section[data-testid="stSidebar"] div[data-testid="stSidebarUserContent"] {{
            padding-top: 0.25rem !important;
        }}

        section[data-testid="stSidebar"] [data-testid="stSidebarCollapseButton"] button,
        section[data-testid="stSidebar"] [data-testid="stSidebarHeader"] button {{
            color: #94A3B8 !important;
        }}
        section[data-testid="stSidebar"] [data-testid="stSidebarCollapseButton"] button:hover,
        section[data-testid="stSidebar"] [data-testid="stSidebarHeader"] button:hover {{
            color: #F8FAFC !important;
            background-color: rgba(255, 255, 255, 0.08) !important;
        }}

        section[data-testid="stSidebar"] hr {{
            border-color: rgba(255, 255, 255, 0.1) !important;
            margin: 0.9rem 0 !important;
        }}

        section[data-testid="stSidebar"] h3,
        section[data-testid="stSidebar"] [data-testid="stHeading"] h3 {{
            font-size: 0.95rem !important;
            font-weight: 700 !important;
            text-transform: none !important;
            letter-spacing: -0.015em !important;
            color: #F8FAFC !important;
            margin-top: 0.15rem !important;
            margin-bottom: 0.45rem !important;
            padding: 0 !important;
        }}

        section[data-testid="stSidebar"] [data-testid="stCaptionContainer"],
        section[data-testid="stSidebar"] [data-testid="stCaptionContainer"] p,
        section[data-testid="stSidebar"] .stCaption {{
            color: #94A3B8 !important;
        }}

        /* Stacked Brand Header on Dark Navy */
        .fintech-brand {{
            padding-bottom: 0.7rem;
        }}
        .fintech-logo-mark {{
            margin-bottom: 10px;
            line-height: 0;
        }}
        .fintech-brand-title {{
            font-size: 1.28rem;
            font-weight: 700;
            color: #F8FAFC;
            letter-spacing: -0.025em;
            line-height: 1.25;
            margin-bottom: 4px;
        }}
        .fintech-brand-caption {{
            font-size: 0.8rem;
            color: #94A3B8;
            line-height: 1.45;
        }}

        /* Status Pill Badges (Light main area defaults) */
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
            margin-top: 8px;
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
            box-shadow: 0 0 0 2px rgba(34, 197, 94, 0.25);
        }}
        .status-dot-offline {{
            background-color: #CA8A04;
            box-shadow: 0 0 0 2px rgba(202, 138, 4, 0.25);
        }}

        /* Status Pill Badges inside Dark Navy Sidebar */
        section[data-testid="stSidebar"] .status-badge-online {{
            background-color: rgba(34, 197, 94, 0.15) !important;
            border: 1px solid rgba(34, 197, 94, 0.35) !important;
            color: #4ADE80 !important;
        }}
        section[data-testid="stSidebar"] .status-badge-offline {{
            background-color: rgba(250, 204, 21, 0.14) !important;
            border: 1px solid rgba(250, 204, 21, 0.35) !important;
            color: #FDE047 !important;
        }}
        section[data-testid="stSidebar"] .status-dot-offline {{
            background-color: #EAB308 !important;
        }}

        /* === UNIFIED SIDEBAR VERTICAL MENUS (NGUỒN DỮ LIỆU + ĐIỀU HƯỚNG) === */
        section[data-testid="stSidebar"] .st-key-sidebar_nav_group,
        section[data-testid="stSidebar"] .st-key-sidebar_nav_group > div,
        section[data-testid="stSidebar"] .st-key-sidebar_nav_group [data-testid="stVerticalBlock"],
        section[data-testid="stSidebar"] .st-key-sidebar_source_group,
        section[data-testid="stSidebar"] .st-key-sidebar_source_group > div,
        section[data-testid="stSidebar"] .st-key-sidebar_source_group [data-testid="stVerticalBlock"] {{
            gap: 4px !important;
            overflow: visible !important;
        }}
        section[data-testid="stSidebar"] .st-key-sidebar_nav_group [data-testid="stElementContainer"],
        section[data-testid="stSidebar"] .st-key-sidebar_nav_group [data-testid="stButton"],
        section[data-testid="stSidebar"] .st-key-sidebar_source_group [data-testid="stElementContainer"],
        section[data-testid="stSidebar"] .st-key-sidebar_source_group [data-testid="stButton"] {{
            margin: 0 !important;
            padding: 0 !important;
            overflow: visible !important;
        }}

        /* Normal menu item (transparent, left-aligned, borderless) */
        section[data-testid="stSidebar"] .st-key-sidebar_nav_group [data-testid="stButton"] button,
        section[data-testid="stSidebar"] .st-key-sidebar_nav_group [data-testid="stBaseButton-secondary"],
        section[data-testid="stSidebar"] .st-key-sidebar_source_group [data-testid="stButton"] button,
        section[data-testid="stSidebar"] .st-key-sidebar_source_group [data-testid="stBaseButton-secondary"] {{
            position: relative !important;
            display: flex !important;
            justify-content: flex-start !important;
            align-items: center !important;
            width: 100% !important;
            min-height: 38px !important;
            height: auto !important;
            padding: 8px 10px 8px 13px !important;
            text-align: left !important;
            background-color: transparent !important;
            color: #CBD5E1 !important;
            border: none !important;
            border-radius: 8px !important;
            font-size: 0.83rem !important;
            font-weight: 500 !important;
            box-shadow: none !important;
            transition: background-color 0.14s ease, color 0.14s ease !important;
        }}

        /* Force inner wrappers left-aligned with clean 8px gap & single-line text */
        section[data-testid="stSidebar"] .st-key-sidebar_nav_group [data-testid="stButton"] button > div,
        section[data-testid="stSidebar"] .st-key-sidebar_nav_group [data-testid="stButton"] button > div > div,
        section[data-testid="stSidebar"] .st-key-sidebar_source_group [data-testid="stButton"] button > div,
        section[data-testid="stSidebar"] .st-key-sidebar_source_group [data-testid="stButton"] button > div > div {{
            display: flex !important;
            justify-content: flex-start !important;
            align-items: center !important;
            width: 100% !important;
            gap: 8px !important;
            margin: 0 !important;
            text-align: left !important;
        }}

        section[data-testid="stSidebar"] .st-key-sidebar_nav_group [data-testid="stButton"] button p,
        section[data-testid="stSidebar"] .st-key-sidebar_source_group [data-testid="stButton"] button p {{
            text-align: left !important;
            margin: 0 !important;
            font-size: 0.825rem !important;
            font-weight: inherit !important;
            color: inherit !important;
            line-height: 1.3 !important;
            white-space: nowrap !important;
        }}

        section[data-testid="stSidebar"] .st-key-sidebar_nav_group [data-testid="stButton"] button [data-testid="stIconMaterial"],
        section[data-testid="stSidebar"] .st-key-sidebar_source_group [data-testid="stButton"] button [data-testid="stIconMaterial"] {{
            color: #94A3B8 !important;
            font-size: 1.15rem !important;
            flex-shrink: 0 !important;
        }}

        /* Hover state */
        section[data-testid="stSidebar"] .st-key-sidebar_nav_group [data-testid="stButton"] button:hover,
        section[data-testid="stSidebar"] .st-key-sidebar_source_group [data-testid="stButton"] button:hover {{
            background-color: rgba(255, 255, 255, 0.08) !important;
            color: #FFFFFF !important;
            border: none !important;
        }}
        section[data-testid="stSidebar"] .st-key-sidebar_nav_group [data-testid="stButton"] button:hover [data-testid="stIconMaterial"],
        section[data-testid="stSidebar"] .st-key-sidebar_source_group [data-testid="stButton"] button:hover [data-testid="stIconMaterial"] {{
            color: #FFFFFF !important;
        }}

        /* Active state (Identical bold highlight + bright left vertical bar for BOTH menus) */
        section[data-testid="stSidebar"] [class*="st-key-nav_btn_active_"] [data-testid="stButton"] button,
        section[data-testid="stSidebar"] [class*="st-key-nav_btn_active_"] [data-testid="stButton"] button:hover,
        section[data-testid="stSidebar"] [class*="st-key-src_btn_active_"] [data-testid="stButton"] button,
        section[data-testid="stSidebar"] [class*="st-key-src_btn_active_"] [data-testid="stButton"] button:hover {{
            background-color: rgba(59, 130, 246, 0.18) !important;
            color: #FFFFFF !important;
            font-weight: 600 !important;
            border: none !important;
            border-radius: 8px !important;
            box-shadow: none !important;
        }}
        section[data-testid="stSidebar"] [class*="st-key-nav_btn_active_"] [data-testid="stButton"] button::before,
        section[data-testid="stSidebar"] [class*="st-key-src_btn_active_"] [data-testid="stButton"] button::before {{
            content: "" !important;
            position: absolute !important;
            left: 0px !important;
            top: 50% !important;
            transform: translateY(-50%) !important;
            width: 4px !important;
            height: 24px !important;
            border-radius: 999px !important;
            background-color: #3B82F6 !important;
        }}
        section[data-testid="stSidebar"] [class*="st-key-nav_btn_active_"] [data-testid="stButton"] button p,
        section[data-testid="stSidebar"] [class*="st-key-src_btn_active_"] [data-testid="stButton"] button p {{
            color: #FFFFFF !important;
            font-weight: 600 !important;
        }}
        section[data-testid="stSidebar"] [class*="st-key-nav_btn_active_"] [data-testid="stButton"] button [data-testid="stIconMaterial"],
        section[data-testid="stSidebar"] [class*="st-key-src_btn_active_"] [data-testid="stButton"] button [data-testid="stIconMaterial"] {{
            color: #60A5FA !important;
        }}

        /* Sidebar Refresh / Sync Button on Dark Navy */
        section[data-testid="stSidebar"] .st-key-sidebar_refresh_btn button {{
            background-color: #1E293B !important;
            color: #F1F5F9 !important;
            border: 1px solid #334155 !important;
            border-radius: 8px !important;
            font-size: 0.82rem !important;
            font-weight: 500 !important;
            padding: 0.5rem 0.75rem !important;
            box-shadow: 0 1px 2px rgba(0, 0, 0, 0.2) !important;
            transition: all 0.15s ease !important;
        }}
        section[data-testid="stSidebar"] .st-key-sidebar_refresh_btn button p,
        section[data-testid="stSidebar"] .st-key-sidebar_refresh_btn button [data-testid="stIconMaterial"] {{
            color: #F1F5F9 !important;
        }}
        section[data-testid="stSidebar"] .st-key-sidebar_refresh_btn button:hover {{
            background-color: #334155 !important;
            border-color: #475569 !important;
            color: #FFFFFF !important;
        }}

        /* Sidebar Selectbox, Uploader, Number Input & Summary Box on Dark Navy */
        section[data-testid="stSidebar"] [data-testid="stSelectbox"] label p,
        section[data-testid="stSidebar"] [data-testid="stFileUploader"] label p,
        section[data-testid="stSidebar"] [data-testid="stNumberInput"] label p {{
            color: #CBD5E1 !important;
            font-size: 0.82rem !important;
            font-weight: 500 !important;
        }}
        section[data-testid="stSidebar"] [data-testid="stTooltipIcon"] svg {{
            color: #94A3B8 !important;
            stroke: #94A3B8 !important;
        }}

        section[data-testid="stSidebar"] [data-testid="stSelectbox"] div[data-baseweb="select"] > div {{
            background-color: #1E293B !important;
            border: 1px solid #334155 !important;
            border-radius: 8px !important;
            color: #F8FAFC !important;
        }}
        section[data-testid="stSidebar"] [data-testid="stSelectbox"] div[data-baseweb="select"] > div:hover {{
            border-color: #475569 !important;
        }}
        section[data-testid="stSidebar"] [data-testid="stSelectbox"] div[data-baseweb="select"] > div:focus-within {{
            border-color: #3B82F6 !important;
            box-shadow: 0 0 0 2px rgba(59, 130, 246, 0.25) !important;
        }}
        section[data-testid="stSidebar"] [data-testid="stSelectbox"] div[data-baseweb="select"] span,
        section[data-testid="stSidebar"] [data-testid="stSelectbox"] div[data-baseweb="select"] input,
        section[data-testid="stSidebar"] [data-testid="stSelectbox"] div[data-baseweb="select"] div {{
            color: #F8FAFC !important;
        }}
        section[data-testid="stSidebar"] [data-testid="stSelectbox"] div[data-baseweb="select"] svg {{
            fill: #CBD5E1 !important;
            color: #CBD5E1 !important;
        }}

        section[data-testid="stSidebar"] [data-testid="stFileUploader"] section {{
            background-color: #1E293B !important;
            border: 1px dashed #475569 !important;
            border-radius: 10px !important;
            padding: 10px !important;
            color: #E2E8F0 !important;
        }}
        section[data-testid="stSidebar"] [data-testid="stFileUploader"] section span,
        section[data-testid="stSidebar"] [data-testid="stFileUploader"] section small,
        section[data-testid="stSidebar"] [data-testid="stFileUploader"] section div {{
            color: #CBD5E1 !important;
        }}
        section[data-testid="stSidebar"] [data-testid="stFileUploader"] section button {{
            background-color: #334155 !important;
            color: #F8FAFC !important;
            border: 1px solid #475569 !important;
            border-radius: 6px !important;
        }}
        section[data-testid="stSidebar"] [data-testid="stFileUploader"] section button:hover {{
            background-color: #475569 !important;
            color: #FFFFFF !important;
        }}
        section[data-testid="stSidebar"] [data-testid="stFileUploaderFile"] {{
            color: #F8FAFC !important;
        }}
        section[data-testid="stSidebar"] [data-testid="stFileUploaderFileName"],
        section[data-testid="stSidebar"] [data-testid="stFileUploaderFile"] small {{
            color: #E2E8F0 !important;
        }}
        section[data-testid="stSidebar"] [data-testid="stFileUploaderDeleteBtn"] button {{
            color: #CBD5E1 !important;
        }}

        section[data-testid="stSidebar"] [data-testid="stNumberInput"] > div > div {{
            background-color: #1E293B !important;
            border: 1px solid #334155 !important;
            border-radius: 8px !important;
        }}
        section[data-testid="stSidebar"] [data-testid="stNumberInput"] input {{
            background-color: #1E293B !important;
            color: #F8FAFC !important;
            border: none !important;
            font-variant-numeric: tabular-nums !important;
        }}
        section[data-testid="stSidebar"] [data-testid="stNumberInput"] button {{
            background-color: #1E293B !important;
            color: #CBD5E1 !important;
            border-color: #334155 !important;
        }}
        section[data-testid="stSidebar"] [data-testid="stNumberInput"] button:hover {{
            background-color: #334155 !important;
            color: #FFFFFF !important;
        }}

        .sidebar-source-summary {{
            background-color: rgba(30, 41, 59, 0.85);
            border: 1px solid #334155;
            border-radius: 10px;
            padding: 10px 12px;
            margin-top: 8px;
            margin-bottom: 6px;
            font-size: 0.78rem;
            color: #CBD5E1;
            line-height: 1.55;
            font-variant-numeric: tabular-nums;
        }}
        .sidebar-source-summary strong {{
            color: #F8FAFC;
        }}

        /* =========================================================
           MAIN CONTENT AREA CONTROLS (LIGHT THEME #F8FAFC / #FFFFFF)
           ========================================================= */
        [data-testid="stMain"] [data-testid="stSelectbox"] div[data-baseweb="select"] > div,
        [data-testid="stMain"] [data-testid="stTextInput"] input {{
            background-color: #FFFFFF !important;
            border: 1px solid #CBD5E1 !important;
            border-radius: 8px !important;
            color: #0F172A !important;
            font-size: 0.88rem !important;
            transition: border-color 0.15s ease, box-shadow 0.15s ease !important;
        }}
        [data-testid="stMain"] [data-testid="stSelectbox"] div[data-baseweb="select"] > div:hover,
        [data-testid="stMain"] [data-testid="stTextInput"] input:hover {{
            border-color: #94A3B8 !important;
        }}
        [data-testid="stMain"] [data-testid="stSelectbox"] div[data-baseweb="select"] > div:focus-within,
        [data-testid="stMain"] [data-testid="stTextInput"] input:focus {{
            border-color: #2563EB !important;
            box-shadow: 0 0 0 2px rgba(37, 99, 235, 0.12) !important;
        }}
        [data-testid="stMain"] [data-testid="stSelectbox"] label p,
        [data-testid="stMain"] [data-testid="stTextInput"] label p {{
            font-size: 0.82rem !important;
            font-weight: 500 !important;
            color: #475569 !important;
        }}

        /* General Secondary & Download Buttons in Main Area */
        [data-testid="stDownloadButton"] button,
        [data-testid="stMain"] button[kind="secondary"] {{
            background-color: #FFFFFF !important;
            color: #0F172A !important;
            border: 1px solid #CBD5E1 !important;
            border-radius: 8px !important;
            font-weight: 500 !important;
            box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04) !important;
            transition: all 0.15s ease !important;
        }}
        [data-testid="stDownloadButton"] button:hover,
        [data-testid="stMain"] button[kind="secondary"]:hover {{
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
            min-height: 126px;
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

        /* Prevent truncation on KPI card labels (<label data-testid="stMetricLabel">) in Streamlit 1.66 */
        [data-testid="stMetricLabel"] {{
            min-height: 0 !important;
            height: auto !important;
            overflow: visible !important;
            align-items: flex-start !important;
            flex-wrap: nowrap !important;
        }}
        [data-testid="stMetricLabel"],
        [data-testid="stMetricLabel"] > div,
        [data-testid="stMetricLabel"] [data-testid="stMarkdownContainer"],
        [data-testid="stMetricLabel"] [data-testid="stMarkdownContainer"] p,
        [data-testid="stMetricLabel"] p {{
            font-size: 0.78rem !important;
            color: #475569 !important;
            font-weight: 500 !important;
            line-height: 1.35 !important;
            overflow: visible !important;
            text-overflow: unset !important;
            white-space: normal !important;
            word-break: break-word !important;
            max-width: none !important;
        }}

        /* Override Streamlit default red accents on Radio & Toggle to Fintech Blue (#2563EB) */
        [data-testid="stMain"] [data-testid="stRadio"] input:checked + div,
        [data-testid="stMain"] [data-baseweb="checkbox"] input:checked + div {{
            background-color: #2563EB !important;
            border-color: #2563EB !important;
        }}
        [data-testid="stMain"] [data-testid="stTabs"] [data-baseweb="tab-highlight"] {{
            background-color: #2563EB !important;
        }}

        /* Equal-height quick-prompt buttons on Chatbot page */
        [class*="st-key-btn_q_"],
        [class*="st-key-btn_q_"] > div,
        [class*="st-key-btn_q_"] [data-testid="stButton"],
        [class*="st-key-btn_q_"] [data-testid="stButton"] button {{
            height: 100% !important;
            min-height: 44px !important;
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

        /* Subtle Transparency Badge under AI Chatbot Replies */
        .chat-meta-badge {{
            display: inline-flex;
            flex-wrap: wrap;
            align-items: center;
            gap: 6px;
            margin-top: 8px;
            padding: 3px 10px;
            border-radius: 999px;
            background-color: #F1F5F9;
            border: 1px solid #E2E8F0;
            color: #475569;
            font-size: 0.72rem;
            font-weight: 500;
            line-height: 1.35;
            font-variant-numeric: tabular-nums;
        }}
        .chat-meta-badge.engine-gemini {{
            background-color: #EFF6FF;
            border-color: #BFDBFE;
            color: #1D4ED8;
        }}
        .chat-meta-badge.engine-fallback {{
            background-color: #FEFCE8;
            border-color: #FEF08A;
            color: #854D0E;
        }}

        /* =========================================================
           LEGAL & TAX PAGE (FINTECH SAAS CARDS, PROGRESS BAR, TABS)
           ========================================================= */
        .tax-context-bar {{
            display: flex;
            flex-wrap: wrap;
            align-items: center;
            gap: 8px;
            margin-top: -4px;
            margin-bottom: 18px;
        }}
        .tax-chip {{
            display: inline-flex;
            align-items: center;
            gap: 6px;
            padding: 5px 12px;
            border-radius: 999px;
            background-color: #FFFFFF;
            border: 1px solid #E2E8F0;
            color: #475569;
            font-size: 0.78rem;
            font-weight: 500;
            line-height: 1.2;
            font-variant-numeric: tabular-nums;
            box-shadow: 0 1px 2px rgba(15, 23, 42, 0.03);
        }}
        .tax-chip strong {{
            color: #0F172A;
            font-weight: 600;
        }}
        .tax-chip-dot {{
            width: 6px;
            height: 6px;
            border-radius: 50%;
            background-color: #3B82F6;
            flex-shrink: 0;
        }}

        /* 1x4 Tax KPI Grid (equal height, color hierarchy, zero truncation) */
        .tax-kpi-grid {{
            display: grid;
            grid-template-columns: repeat(4, minmax(0, 1fr));
            gap: 16px;
            margin-bottom: 18px;
        }}
        @media (max-width: 1100px) {{
            .tax-kpi-grid {{
                grid-template-columns: repeat(2, minmax(0, 1fr));
            }}
        }}
        .tax-kpi-card {{
            background-color: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-radius: 12px;
            padding: 16px 18px;
            min-height: 122px;
            box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            transition: transform 0.15s ease, box-shadow 0.15s ease, border-color 0.15s ease;
        }}
        .tax-kpi-card:hover {{
            transform: translateY(-2px);
            box-shadow: 0 6px 16px rgba(15, 23, 42, 0.06);
            border-color: #CBD5E1;
        }}
        .tax-kpi-card.is-net {{
            background-color: #F0FDF4;
            border: 1px solid #BBF7D0;
            border-left: 4px solid #10B981;
        }}
        .tax-kpi-label {{
            font-size: 0.82rem;
            font-weight: 500;
            color: #475569;
            line-height: 1.35;
        }}
        .tax-kpi-value {{
            font-size: clamp(0.96rem, 1.22vw, 1.26rem);
            font-weight: 700;
            color: #0F172A;
            font-variant-numeric: tabular-nums;
            letter-spacing: -0.025em;
            line-height: 1.3;
            margin: 6px 0 8px 0;
            word-break: keep-all;
        }}
        .tax-kpi-value.is-deduct {{
            color: #B45309;
        }}
        .tax-kpi-value.is-net {{
            color: #047857;
        }}
        .tax-kpi-sub {{
            font-size: 0.74rem;
            color: #64748B;
            font-weight: 500;
            line-height: 1.25;
        }}
        .tax-kpi-sub.is-deduct {{
            display: inline-flex;
            align-items: center;
            width: fit-content;
            padding: 2px 9px;
            border-radius: 999px;
            background-color: #FEF3C7;
            color: #B45309;
            font-weight: 600;
        }}
        .tax-kpi-sub.is-net-pill {{
            display: inline-flex;
            align-items: center;
            width: fit-content;
            padding: 3px 10px;
            border-radius: 999px;
            background-color: #DCFCE7;
            color: #15803D;
            font-weight: 600;
            font-variant-numeric: tabular-nums;
        }}

        /* Annual Threshold Card + Horizontal Progress Bar */
        .tax-threshold-card {{
            background-color: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-left: 4px solid #10B981;
            border-radius: 12px;
            padding: 20px 22px;
            margin-bottom: 20px;
            box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
        }}
        .tax-threshold-card.is-exceeded {{
            border-left-color: #F59E0B;
        }}
        .tax-threshold-head {{
            display: flex;
            flex-wrap: wrap;
            justify-content: space-between;
            align-items: center;
            gap: 10px;
            margin-bottom: 14px;
        }}
        .tax-threshold-title {{
            font-size: 0.98rem;
            font-weight: 700;
            color: #0F172A;
            letter-spacing: -0.015em;
        }}
        .tax-status-pill {{
            display: inline-flex;
            align-items: center;
            gap: 6px;
            padding: 4px 11px;
            border-radius: 999px;
            font-size: 0.72rem;
            font-weight: 700;
            letter-spacing: 0.03em;
            text-transform: uppercase;
        }}
        .tax-status-pill.is-exceeded {{
            background-color: #FEF3C7;
            color: #B45309;
            border: 1px solid #FDE68A;
        }}
        .tax-status-pill.is-safe {{
            background-color: #DCFCE7;
            color: #15803D;
            border: 1px solid #BBF7D0;
        }}
        .tax-progress-row {{
            display: flex;
            flex-wrap: wrap;
            justify-content: space-between;
            align-items: baseline;
            gap: 8px;
            margin-bottom: 7px;
            font-size: 0.8rem;
            font-variant-numeric: tabular-nums;
        }}
        .tax-progress-scale {{
            color: #64748B;
            font-weight: 500;
        }}
        .tax-progress-pct {{
            font-weight: 700;
            color: #0F172A;
        }}
        .tax-progress-pct.is-exceeded {{
            color: #B45309;
        }}
        .tax-progress-pct.is-safe {{
            color: #047857;
        }}
        .tax-progress-track {{
            width: 100%;
            height: 10px;
            background-color: #F1F5F9;
            border-radius: 999px;
            overflow: hidden;
            margin-bottom: 14px;
        }}
        .tax-progress-fill {{
            height: 100%;
            border-radius: 999px;
            transition: width 0.3s ease;
        }}
        .tax-progress-fill.is-exceeded {{
            background: linear-gradient(90deg, #F59E0B 0%, #D97706 100%);
        }}
        .tax-progress-fill.is-safe {{
            background: linear-gradient(90deg, #10B981 0%, #059669 100%);
        }}
        .tax-threshold-body {{
            font-size: 0.86rem;
            color: #334155;
            line-height: 1.55;
        }}
        .tax-threshold-meta {{
            display: flex;
            flex-direction: column;
            gap: 6px;
            margin-top: 12px;
            padding-top: 12px;
            border-top: 1px solid #F1F5F9;
            font-size: 0.8rem;
            color: #475569;
            line-height: 1.5;
            font-variant-numeric: tabular-nums;
        }}
        .tax-annualized-note {{
            display: inline-flex;
            align-items: flex-start;
            gap: 7px;
            padding: 8px 12px;
            border-radius: 8px;
            background-color: #F8FAFC;
            border: 1px solid #E2E8F0;
            color: #475569;
            font-size: 0.79rem;
            margin-top: 4px;
        }}
        .tax-annualized-note.is-early {{
            background-color: #EFF6FF;
            border-color: #BFDBFE;
            color: #1E40AF;
        }}

        /* Streamlit Tabs styling (Fintech SaaS clean underline) */
        [data-testid="stMain"] [data-testid="stTabs"] [role="tablist"] {{
            gap: 6px;
            border-bottom: 1px solid #E2E8F0;
            margin-bottom: 14px;
        }}
        [data-testid="stMain"] [data-testid="stTabs"] button[role="tab"] {{
            font-size: 0.88rem !important;
            font-weight: 600 !important;
            color: #64748B !important;
            padding: 8px 14px !important;
            border-radius: 8px 8px 0 0 !important;
        }}
        [data-testid="stMain"] [data-testid="stTabs"] button[role="tab"][aria-selected="true"] {{
            color: #1D4ED8 !important;
            background-color: rgba(37, 99, 235, 0.06) !important;
        }}

        /* Equal-height 3-column Info Cards inside Tabs */
        .tax-card-grid-3 {{
            display: grid;
            grid-template-columns: repeat(3, minmax(0, 1fr));
            gap: 16px;
            align-items: stretch;
        }}
        @media (max-width: 1024px) {{
            .tax-card-grid-3 {{
                grid-template-columns: 1fr;
            }}
        }}
        .tax-info-card {{
            background-color: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-radius: 12px;
            padding: 18px 20px;
            height: 100%;
            box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
            display: flex;
            flex-direction: column;
            gap: 10px;
        }}
        .tax-info-card.brand-shopee {{
            border-top: 3px solid #F95022;
        }}
        .tax-info-card.brand-tiktok {{
            border-top: 3px solid #0E7490;
        }}
        .tax-info-card.brand-lazada {{
            border-top: 3px solid #10327A;
        }}
        .tax-card-tag {{
            display: inline-block;
            width: fit-content;
            padding: 2px 9px;
            border-radius: 999px;
            background-color: #F1F5F9;
            color: #475569;
            font-size: 0.72rem;
            font-weight: 600;
        }}
        .tax-card-heading {{
            font-size: 0.96rem;
            font-weight: 700;
            color: #0F172A;
            line-height: 1.35;
            margin: 0;
        }}
        .tax-card-list {{
            margin: 0;
            padding-left: 18px;
            color: #334155;
            font-size: 0.84rem;
            line-height: 1.6;
        }}
        .tax-card-list li {{
            margin-bottom: 6px;
        }}
        .tax-card-list li:last-child {{
            margin-bottom: 0;
        }}

        /* Tab 2: Calendar Milestones & Numbered Cashflow Recommendations */
        .tax-milestone-item {{
            display: flex;
            align-items: flex-start;
            gap: 14px;
            padding: 12px 14px;
            border-radius: 10px;
            background-color: #F8FAFC;
            border: 1px solid #E2E8F0;
        }}
        .tax-date-badge {{
            min-width: 64px;
            padding: 8px 10px;
            border-radius: 10px;
            background: linear-gradient(135deg, #2563EB 0%, #1D4ED8 100%);
            color: #FFFFFF;
            text-align: center;
            font-weight: 700;
            font-size: 0.96rem;
            line-height: 1.1;
            font-variant-numeric: tabular-nums;
            flex-shrink: 0;
            box-shadow: 0 2px 5px rgba(37, 99, 235, 0.22);
        }}
        .tax-date-badge.is-secondary {{
            background: linear-gradient(135deg, #0F172A 0%, #1E293B 100%);
            box-shadow: 0 2px 5px rgba(15, 23, 42, 0.2);
        }}
        .tax-date-badge span {{
            display: block;
            font-size: 0.64rem;
            font-weight: 500;
            opacity: 0.85;
            text-transform: uppercase;
            margin-bottom: 2px;
        }}
        .tax-item-title {{
            font-size: 0.88rem;
            font-weight: 700;
            color: #0F172A;
            margin-bottom: 3px;
        }}
        .tax-item-desc {{
            font-size: 0.82rem;
            color: #475569;
            line-height: 1.5;
        }}

        .tax-step-item {{
            display: flex;
            align-items: flex-start;
            gap: 12px;
            padding: 11px 14px;
            border-radius: 10px;
            background-color: #F8FAFC;
            border: 1px solid #E2E8F0;
        }}
        .tax-step-num {{
            width: 30px;
            height: 30px;
            border-radius: 8px;
            background-color: #EFF6FF;
            border: 1px solid #BFDBFE;
            color: #1D4ED8;
            font-size: 0.78rem;
            font-weight: 700;
            font-variant-numeric: tabular-nums;
            display: flex;
            align-items: center;
            justify-content: center;
            flex-shrink: 0;
        }}

        /* Subtle Neutral Footer Disclaimer Strip (no duplicate yellow box) */
        .tax-disclaimer-strip {{
            display: flex;
            align-items: flex-start;
            gap: 10px;
            margin-top: 22px;
            padding: 11px 15px;
            border-radius: 10px;
            background-color: #F1F5F9;
            border: 1px solid #E2E8F0;
            color: #475569;
            font-size: 0.79rem;
            line-height: 1.5;
        }}
        .tax-disclaimer-strip svg {{
            flex-shrink: 0;
            margin-top: 2px;
            color: #64748B;
        }}

        /* =========================================================
           FINTECH SAAS EXPANDER (WHITE CARD, SUBTLE BORDER)
           ========================================================= */
        div[data-testid="stExpander"] {{
            background-color: #FFFFFF !important;
            border: 1px solid #E2E8F0 !important;
            border-radius: 12px !important;
            box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04) !important;
            overflow: hidden !important;
        }}
        div[data-testid="stExpander"] > details {{
            background-color: #FFFFFF !important;
            border: none !important;
            border-radius: 12px !important;
        }}
        div[data-testid="stExpander"] > details > summary {{
            background-color: #FFFFFF !important;
            color: #0F172A !important;
            font-weight: 600 !important;
            padding: 13px 18px !important;
            border-radius: 12px !important;
            transition: background-color 0.15s ease !important;
        }}
        div[data-testid="stExpander"] > details > summary:hover {{
            background-color: #F8FAFC !important;
        }}
        div[data-testid="stExpander"] > details > summary p {{
            color: #0F172A !important;
            font-weight: 600 !important;
            font-size: 0.94rem !important;
            margin: 0 !important;
        }}
        div[data-testid="stExpander"] > details > summary svg {{
            color: #64748B !important;
        }}
        div[data-testid="stExpander"] [data-testid="stExpanderDetails"] {{
            background-color: #FFFFFF !important;
            border-top: 1px solid #F1F5F9 !important;
            padding: 12px 18px 18px 18px !important;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )
