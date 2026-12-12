"""
Chatbot AI / Local NLP & Entity Engine (Tier 1 — 100% Offline)
Upgraded to 10 domain intents (TF-IDF + Cosine Similarity + exact keyword rules),
Entity Extraction (Platform, Month, Currency/Percent, Campaign keyword),
Confidence Threshold guard (0.22) against out-of-scope hallucination,
and direct live binding to metrics, recommendations, Linear Regression,
tax_config.py (5% PIT + 5% VAT, 1 tỷ/năm), TikTok Uploader, and AccessTrade Live API.
"""

import re
from typing import Dict, Any, List, Optional, Tuple
import pandas as pd
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from services.metrics import compute_kpis
from services.analytics import aggregate_by_platform, aggregate_by_month, get_top_products
from services.recommendation import generate_recommendations
from ai.linear_regression import train_and_forecast_monthly_revenue
from config.tax_config import (
    PIT_WITHHOLDING_RATE,
    VAT_WITHHOLDING_RATE,
    ANNUAL_COMMISSION_THRESHOLD,
    LEGAL_SOURCES,
    SIMULATION_DISCLAIMER,
    compute_tax_simulation,
)

CONFIDENCE_THRESHOLD = 0.22

# Backwards-compatible mapping for legacy tests calling identify_intent()
LEGACY_INTENT_MAP: Dict[str, str] = {
    "overview_revenue": "revenue_query",
    "top_products": "product_comparison",
    "platform_compare": "platform_comparison",
    "forecast": "forecast_query",
    "campaign_optimize": "campaign_recommendation",
}

# 10-intent Vietnamese training corpus
INTENT_SAMPLES: Dict[str, List[str]] = {
    "overview_revenue": [
        "doanh thu tháng này là bao nhiêu",
        "tổng doanh thu hiện tại",
        "tổng hoa hồng nhận được là bao nhiêu",
        "tình hình doanh số và lợi nhuận hoạt động",
        "tổng tiền hoa hồng và chi phí quảng cáo",
        "cho tôi biết doanh thu và đơn hàng",
        "báo cáo doanh thu gmv hoa hồng roi",
        "doanh thu shopee tháng gần nhất là bao nhiêu",
        "hoa hồng lazada tháng 9 bao nhiêu",
    ],
    "top_products": [
        "sản phẩm nào bán tốt nhất",
        "top sản phẩm bán chạy nhất",
        "sản phẩm nào có doanh thu cao nhất",
        "mặt hàng nào có hoa hồng cao nhất",
        "sản phẩm nào có roi cao nhất",
        "sản phẩm ngôi sao hiệu quả nhất hiện nay",
        "đánh giá hiệu quả từng sản phẩm",
    ],
    "platform_compare": [
        "nền tảng nào đang có doanh thu cao nhất",
        "so sánh shopee và lazada",
        "so sánh hiệu quả giữa các sàn thương mại điện tử",
        "sàn nào có roi tốt nhất",
        "sàn nào mang lại nhiều hoa hồng nhất",
        "tỷ trọng doanh số giữa shopee lazada và tiktok shop",
    ],
    "forecast": [
        "dự đoán doanh thu tháng tới",
        "dự báo doanh số tháng sau",
        "xu hướng doanh thu trong tương lai",
        "tháng tới có tăng trưởng không",
        "mô hình hồi quy tuyến tính ai dự đoán thế nào",
        "chỉ số r2 mae rmse dự báo tháng tiếp theo",
    ],
    "campaign_optimize": [
        "nên tập trung vào sản phẩm nào để tối ưu",
        "gợi ý tối ưu chiến dịch affiliate",
        "sản phẩm nào đang đốt tiền ads cần cắt giảm",
        "cần cắt giảm chi phí quảng cáo ở đâu",
        "làm sao để tăng roi và tỷ lệ chuyển đổi cr",
        "chiến lược phân bổ ngân sách marketing",
        "cảnh báo sản phẩm roi thấp cr thấp",
    ],
    "tax_legal": [
        "thuế tncn và gtgt phải nộp bao nhiêu",
        "tính thuế tạm khấu trừ 5 phần trăm hoa hồng",
        "quy định thuế affiliate 2026 mới nhất",
        "ngưỡng 1 tỷ đồng một năm tính như thế nào",
        "luật 109 2025 qh15 nghị định 141 2026 công văn 7403",
        "ước tính thuế và hoa hồng thực nhận sau thuế",
        "quyết toán thuế cuối năm hoàn thuế affiliate",
    ],
    "what_if": [
        "nếu hoa hồng 1 2 tỷ một năm thì thuế bao nhiêu",
        "nếu doanh thu hoa hồng đạt 800 triệu có phải nộp thuế không",
        "giả sử giảm chi phí ads 20 phần trăm thì lợi nhuận tăng bao nhiêu",
        "nếu cắt giảm 30 phần trăm tiền quảng cáo roi thay đổi ra sao",
        "mô phỏng giả định thuế cho mức hoa hồng 1 5 tỷ",
        "thử tính thuế nếu hoa hồng năm là 900 triệu",
    ],
    "tiktok_settlement": [
        "tỷ lệ hoàn tiền và thời gian quyết toán trung bình",
        "tổng hoa hồng đã quyết toán trên file tiktok shop",
        "có bao nhiêu đơn đã quyết toán và bao nhiêu đơn hoàn tiền",
        "thống kê đơn hoàn hủy số món đã hoàn tiền tiktok",
        "trạng thái quyết toán đơn hàng tiktok shop",
    ],
    "accesstrade_campaigns": [
        "trạng thái api accesstrade và số chiến dịch thật",
        "top chiến dịch hoa hồng nổi bật trên accesstrade",
        "danh sách chiến dịch đang mở trên accesstrade",
        "có chiến dịch ngân hàng tài chính nào trên accesstrade không",
        "chiến dịch shopee merchant hoa hồng cao trên accesstrade",
    ],
    "help_capabilities": [
        "bạn làm được gì",
        "trợ lý hỗ trợ những tính năng nào",
        "hướng dẫn cách hỏi chatbot",
        "bạn có thể giúp tôi việc gì",
        "xin chào giới thiệu chức năng của bạn",
    ],
}

_PLATFORM_PATTERNS: List[Tuple[str, str]] = [
    ("TikTok Shop", r"\btik\s*tok(?:\s*shop)?\b"),
    ("Shopee", r"\bshopee\b"),
    ("Lazada", r"\blazada\b"),
]

_CAMPAIGN_TOPICS = [
    "ngân hàng", "tài chính", "bảo hiểm", "chứng khoán", "vay",
    "shopee", "lazada", "tiki", "tiktok", "du lịch", "làm đẹp",
    "mỹ phẩm", "thời trang", "điện tử", "giáo dục", "công nghệ",
]

# Generic Vietnamese question stopwords excluded from TF-IDF to prevent false matches on out-of-scope queries
_VI_STOPWORDS = [
    "là", "và", "của", "cho", "tôi", "biết", "có", "không", "thế", "nào",
    "bao", "nhiêu", "như", "vậy", "thì", "một", "các", "những", "đang",
    "được", "về", "ở", "đâu", "hôm", "nay", "này", "ra", "sao", "hay",
    "để", "với", "trên", "từ", "trong", "cần", "phải", "nên", "mình",
]


def _format_vnd(val: float) -> str:
    return f"{int(round(val)):,} ₫"


def _parse_money_vnd(query_lower: str) -> Optional[float]:
    """Extracts Vietnamese monetary amounts like '1,2 tỷ', '1.5 tỷ', '800 triệu', '500k'."""
    m_bil = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:tỷ|ty|tỉ|ti)\b", query_lower)
    if m_bil:
        return float(m_bil.group(1).replace(",", ".")) * 1_000_000_000

    m_mil = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:triệu|trieu|tr)\b", query_lower)
    if m_mil:
        return float(m_mil.group(1).replace(",", ".")) * 1_000_000

    m_k = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:nghìn|nghin|ngàn|ngan|k)\b", query_lower)
    if m_k:
        return float(m_k.group(1).replace(",", ".")) * 1_000

    return None


def _parse_percent(query_lower: str) -> Optional[float]:
    """Extracts percentages like '20%', '15,5%', '20 phần trăm'."""
    m_pct = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:%|phần\s*trăm|phan\s*tram)", query_lower)
    if m_pct:
        return float(m_pct.group(1).replace(",", "."))
    return None


def extract_entities(query: str, df: Optional[pd.DataFrame] = None) -> Dict[str, Any]:
    """
    Extracts structured domain entities from a Vietnamese user query:
      - platforms (list), platform (single matched platform if exactly 1)
      - month (resolved YYYY-MM), month_requested (raw string), month_missing (bool)
      - amount_vnd (float), percent (float)
      - campaign_keyword (str)
    """
    q_lower = (query or "").lower().strip()
    available_months: List[str] = []
    if df is not None and not df.empty and "month" in df.columns:
        available_months = sorted(df["month"].dropna().astype(str).unique().tolist())

    # 1. Platforms
    platforms: List[str] = []
    for plat_name, pattern in _PLATFORM_PATTERNS:
        if re.search(pattern, q_lower):
            platforms.append(plat_name)
    single_platform = platforms[0] if len(platforms) == 1 else None

    # 2. Month
    resolved_month: Optional[str] = None
    month_requested: Optional[str] = None
    month_missing = False

    # Pattern A: YYYY-MM (e.g. 2026-09)
    m_iso = re.search(r"\b(20\d{2})-(0?[1-9]|1[0-2])\b", q_lower)
    # Pattern B: MM/YYYY or MM-YYYY (e.g. 09/2026)
    m_mmyyyy = re.search(r"\b(0?[1-9]|1[0-2])[/\-](20\d{2})\b", q_lower)
    # Pattern C: tháng M năm YYYY or tháng M/YYYY
    m_thang_yr = re.search(r"(?:tháng|thang|t)\s*(0?[1-9]|1[0-2])\s*(?:năm|nam|/|-)\s*(20\d{2})\b", q_lower)
    # Pattern D: tháng M or tM (standalone)
    m_thang = re.search(r"(?:\btháng|\bthang)\s*(0?[1-9]|1[0-2])\b|\bt(0?[1-9]|1[0-2])\b", q_lower)
    # Pattern E: relative latest month
    is_latest_month = any(
        kw in q_lower
        for kw in ["tháng gần nhất", "tháng mới nhất", "tháng cuối", "tháng vừa rồi"]
    )

    candidate_ym: Optional[str] = None
    if m_iso:
        candidate_ym = f"{m_iso.group(1)}-{int(m_iso.group(2)):02d}"
        month_requested = candidate_ym
    elif m_thang_yr:
        candidate_ym = f"{m_thang_yr.group(2)}-{int(m_thang_yr.group(1)):02d}"
        month_requested = candidate_ym
    elif m_mmyyyy:
        candidate_ym = f"{m_mmyyyy.group(2)}-{int(m_mmyyyy.group(1)):02d}"
        month_requested = candidate_ym
    elif m_thang:
        m_num = int(m_thang.group(1) or m_thang.group(2))
        suffix = f"-{m_num:02d}"
        month_requested = f"tháng {m_num}"
        matches = [m for m in available_months if m.endswith(suffix)]
        if matches:
            resolved_month = matches[-1]
        else:
            month_missing = True
    elif is_latest_month:
        month_requested = "tháng gần nhất"
        if available_months:
            resolved_month = available_months[-1]

    if candidate_ym is not None:
        if candidate_ym in available_months:
            resolved_month = candidate_ym
        else:
            month_missing = True

    # 3. Numbers (currency & percentage)
    amount_vnd = _parse_money_vnd(q_lower)
    percent = _parse_percent(q_lower)

    # 4. Campaign topic keyword
    campaign_keyword: Optional[str] = None
    for topic in _CAMPAIGN_TOPICS:
        if topic in q_lower:
            campaign_keyword = topic
            break

    return {
        "platforms": platforms,
        "platform": single_platform,
        "month": resolved_month,
        "month_requested": month_requested,
        "month_missing": month_missing,
        "available_months": available_months,
        "amount_vnd": amount_vnd,
        "percent": percent,
        "campaign_keyword": campaign_keyword,
    }


def _apply_entity_filters(df: pd.DataFrame, entities: Dict[str, Any]) -> Tuple[pd.DataFrame, List[str]]:
    """Applies extracted single-platform and month filters to a copy of df."""
    if df is None or df.empty:
        return pd.DataFrame() if df is None else df.copy(), []

    sub = df.copy()
    applied_tags: List[str] = []

    if entities.get("platform") and "platform" in sub.columns:
        plat = entities["platform"]
        sub = sub[sub["platform"].astype(str).str.lower() == plat.lower()]
        applied_tags.append(plat)

    if entities.get("month") and "month" in sub.columns:
        ym = entities["month"]
        sub = sub[sub["month"].astype(str) == ym]
        applied_tags.append(ym)

    return sub.reset_index(drop=True), applied_tags


def _get_low_roi_ad_burn_products(df: pd.DataFrame, top_n: int = 3) -> pd.DataFrame:
    """Identifies products spending ads with lowest ROI / negative operating profit."""
    if df is None or df.empty or "ad_cost" not in df.columns:
        return pd.DataFrame()

    prod_agg = df.groupby(["product_name", "platform"], as_index=False).agg(
        revenue=("revenue", "sum"),
        commission=("commission", "sum"),
        ad_cost=("ad_cost", "sum"),
        profit=("profit", "sum"),
        orders=("orders", "sum"),
        clicks=("clicks", "sum"),
    )
    with_ads = prod_agg[prod_agg["ad_cost"] > 0].copy()
    if with_ads.empty:
        return pd.DataFrame()

    with_ads["roi"] = np.round(with_ads["commission"] / with_ads["ad_cost"], 2)
    with_ads["cr"] = np.where(
        with_ads["clicks"] > 0,
        np.round(with_ads["orders"] / with_ads["clicks"] * 100.0, 2),
        0.0,
    )
    return with_ads.sort_values(by=["roi", "ad_cost"], ascending=[True, False]).head(top_n).reset_index(drop=True)


class AffiliateChatbotAssistant:
    """
    Tier 1 Local NLP & Entity Engine (100% Offline, TF-IDF + Cosine Similarity + Rules).
    """

    def __init__(self):
        self.vectorizer = TfidfVectorizer(ngram_range=(1, 2), stop_words=_VI_STOPWORDS)
        self.corpus_texts: List[str] = []
        self.corpus_intents: List[str] = []

        for intent, phrases in INTENT_SAMPLES.items():
            for phrase in phrases:
                self.corpus_texts.append(self._preprocess(phrase))
                self.corpus_intents.append(intent)

        self.tfidf_matrix = self.vectorizer.fit_transform(self.corpus_texts)

    def _preprocess(self, text: str) -> str:
        """Simple Vietnamese text normalization."""
        text = (text or "").lower().strip()
        text = re.sub(r"[^\w\s]", " ", text)
        return re.sub(r"\s+", " ", text)

    def classify_intent(self, query: str, data_source: str = "Mô phỏng (6 tháng)") -> Tuple[str, float]:
        """
        Classifies user intent into 10 canonical intents (or 'out_of_scope')
        using TF-IDF Cosine Similarity + deterministic priority keyword rules.
        Returns (intent_name, confidence_ratio_0_to_1).
        """
        raw_q = (query or "").lower().strip()
        clean_q = self._preprocess(query)
        if not clean_q:
            return "out_of_scope", 0.0

        q_vec = self.vectorizer.transform([clean_q])
        similarities = cosine_similarity(q_vec, self.tfidf_matrix)[0]
        best_idx = int(np.argmax(similarities))
        raw_best_score = float(similarities[best_idx])

        # Adjust TF-IDF score by in-vocabulary content coverage so OOV sentences
        # matching only 1 isolated Vietnamese syllable (e.g. 'thời' in 'thời tiết')
        # do not get inflated by L2-normalization.
        content_tokens = [t for t in clean_q.split() if t not in _VI_STOPWORDS]
        vocab = self.vectorizer.vocabulary_
        in_vocab_unigrams = sum(1 for t in content_tokens if t in vocab)
        coverage = (in_vocab_unigrams / len(content_tokens)) if content_tokens else 0.0
        best_score = raw_best_score * coverage if in_vocab_unigrams < 2 else raw_best_score * (0.4 + 0.6 * coverage)

        entities = extract_entities(query)
        has_money = entities["amount_vnd"] is not None
        has_pct = entities["percent"] is not None

        # 1. What-If simulation (hypothetical cues + numeric/percent scenario)
        has_what_if_cue = any(
            w in raw_q
            for w in ["nếu ", "giả sử", "giả định", "what if", "thử tính", "có phải nộp thuế không"]
        )
        if (has_what_if_cue and (has_money or has_pct)) or (
            has_money and any(w in raw_q for w in ["thuế", "nộp thuế", "khấu trừ", "ngưỡng"])
        ) or (
            has_pct and any(w in raw_q for w in ["giảm chi phí", "cắt giảm", "giảm ads", "tăng doanh thu", "tăng lợi nhuận"])
        ):
            return "what_if", max(best_score, 0.92)

        # 2. TikTok Shop settlement / refund queries (distinct from 'quyết toán thuế')
        if any(
            w in raw_q
            for w in [
                "hoàn tiền", "đã quyết toán", "thời gian quyết toán",
                "tỷ lệ hoàn", "đơn hoàn", "đơn hủy", "số món hoàn",
                "trạng thái quyết toán",
            ]
        ) or ("quyết toán" in raw_q and "thuế" not in raw_q):
            return "tiktok_settlement", max(best_score, 0.90)

        # 3. AccessTrade live API & campaigns
        if any(
            w in raw_q
            for w in [
                "accesstrade", "trạng thái api", "chiến dịch thật",
                "chiến dịch đang mở", "chiến dịch hoa hồng", "top chiến dịch",
                "danh sách chiến dịch", "merchant",
            ]
        ) or (
            data_source == "Live API (AccessTrade)"
            and any(w in raw_q for w in ["chiến dịch", "api", "ngân hàng", "tài chính"])
        ):
            return "accesstrade_campaigns", max(best_score, 0.90)

        # 4. Tax & Legal (Law 109/2025/QH15, Decrees 68 & 141/2026, CV 7403)
        if any(
            w in raw_q
            for w in [
                "thuế", "tncn", "gtgt", "vat", "khấu trừ", "1 tỷ", "1 tỉ",
                "ngưỡng", "pháp lý", "luật", "109/2025", "122/2025",
                "68/2026", "141/2026", "7403", "hoàn thuế", "miễn thuế",
                "quyết toán thuế",
            ]
        ):
            return "tax_legal", max(best_score, 0.91)

        # 5. AI Forecast
        if any(
            w in raw_q
            for w in [
                "dự đoán", "dự báo", "tháng tới", "tháng sau",
                "tương lai", "hồi quy", "linear regression", "r2", "mae", "rmse",
            ]
        ):
            return "forecast", max(best_score, 0.88)

        # 6. Campaign Optimization & Ad-Burn Alert
        if any(
            w in raw_q
            for w in [
                "đốt tiền", "roi thấp", "cr thấp", "cắt giảm", "tối ưu",
                "gợi ý", "ngân sách", "lời khuyên", "chiến lược", "cảnh báo",
                "làm sao tăng", "nên tập trung",
            ]
        ):
            return "campaign_optimize", max(best_score, 0.87)

        # 7. Top Products
        if any(w in raw_q for w in ["sản phẩm", "bán chạy", "bán tốt", "mặt hàng", "ngôi sao", "top "]):
            return "top_products", max(best_score, 0.86)

        # 8. Platform Comparison (explicit comparison cues OR >= 2 platforms mentioned)
        if (
            any(w in raw_q for w in ["so sánh", "sàn nào", "nền tảng nào", "tỷ trọng", "hiệu quả giữa"])
            or len(entities["platforms"]) >= 2
        ):
            return "platform_compare", max(best_score, 0.86)

        # 9. Overview Revenue / KPIs (includes single-platform revenue like 'Doanh thu Shopee tháng gần nhất?')
        if any(
            w in raw_q
            for w in [
                "doanh thu", "doanh số", "gmv", "hoa hồng", "lợi nhuận",
                "chi phí ads", "chi phí quảng cáo", "đơn hàng", "tổng quan",
                "roi", "hiệu suất", "lượt nhấp", "clicks", "chuyển đổi",
            ]
        ):
            return "overview_revenue", max(best_score, 0.85)

        # 10. Help / Capabilities
        if any(
            w in raw_q
            for w in [
                "làm được gì", "giúp được gì", "giúp gì", "hướng dẫn",
                "tính năng", "chức năng", "hỗ trợ gì", "bạn là ai",
                "xin chào", "chào bạn", "hello", "help",
            ]
        ):
            return "help_capabilities", max(best_score, 0.85)

        # Confidence threshold guard against out-of-scope queries
        if best_score < CONFIDENCE_THRESHOLD:
            return "out_of_scope", best_score

        return self.corpus_intents[best_idx], best_score

    def identify_intent(self, query: str) -> Tuple[str, float]:
        """Backwards-compatible wrapper preserving legacy 5-intent names for existing tests."""
        canonical, score = self.classify_intent(query)
        if canonical == "out_of_scope":
            return "unknown", score
        return LEGACY_INTENT_MAP.get(canonical, canonical), score

    def _out_of_scope_answer(self, data_source: str) -> str:
        if data_source == "Upload Dữ liệu Thật (Excel/CSV)":
            suggestions = [
                '"Tổng hoa hồng đã quyết toán?"',
                '"Tỷ lệ hoàn tiền & thời gian quyết toán?"',
                '"Ước tính thuế theo file này?"',
            ]
        elif data_source == "Live API (AccessTrade)":
            suggestions = [
                '"Trạng thái API & số chiến dịch thật?"',
                '"Top chiến dịch hoa hồng nổi bật?"',
                '"Nếu hoa hồng 1,2 tỷ/năm thì thuế bao nhiêu?"',
            ]
        else:
            suggestions = [
                '"Doanh thu Shopee tháng gần nhất?"',
                '"Sản phẩm nào đang đốt tiền Ads?"',
                '"Thuế TNCN & GTGT phải nộp bao nhiêu?"',
            ]
        return (
            "Xin lỗi, câu hỏi này nằm ngoài phạm vi phân tích **Fintech & Tiếp thị Liên kết (Affiliate Marketing)** "
            "nên tôi không thể trả lời chính xác từ dữ liệu hiện tại.\n\n"
            "Bạn có thể thử một trong các câu hỏi gợi ý sau:\n"
            + "\n".join(f"- {s}" for s in suggestions)
        )

    def answer_query(
        self,
        query: str,
        df: pd.DataFrame,
        month_summary: Optional[pd.DataFrame] = None,
        data_source: str = "Mô phỏng (6 tháng)",
        extra_context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Generates deterministic, Python-verified answers with structured metadata
        (engine, intent, confidence 0-100%, entities, data_source, filtered_slice_summary).
        """
        extra_context = extra_context or {}
        intent, conf_ratio = self.classify_intent(query, data_source=data_source)
        confidence_pct = round(conf_ratio * 100.0, 1)
        entities = extract_entities(query, df)

        if month_summary is None:
            month_summary = aggregate_by_month(df) if df is not None and not df.empty else pd.DataFrame()

        # Check explicit requested month that does NOT exist in current dataset
        if entities["month_missing"] and intent in {
            "overview_revenue", "top_products", "platform_compare", "campaign_optimize", "tax_legal"
        }:
            avail = ", ".join(entities["available_months"]) if entities["available_months"] else "chưa có dữ liệu"
            return {
                "answer": (
                    f"Không tìm thấy dữ liệu cho **{entities['month_requested']}** trong tập dữ liệu đang lọc.\n\n"
                    f"- **Các tháng hiện có:** {avail}\n"
                    f"- Vui lòng hỏi lại theo các tháng trên hoặc mở rộng bộ lọc trên Sidebar."
                ),
                "engine": "local_nlp",
                "intent": intent,
                "confidence": confidence_pct,
                "entities": entities,
                "data_source": data_source,
                "filtered_slice_summary": {"month_missing": True, "available_months": entities["available_months"]},
                "disclaimer": "Dữ liệu được trích xuất trực tiếp từ Dashboard hiện tại.",
            }

        # Apply single-platform / month filters for data-bound intents
        filtered_df, applied_tags = _apply_entity_filters(df, entities)
        scope_note = f" ({', '.join(applied_tags)})" if applied_tags else ""
        slice_summary: Dict[str, Any] = {"applied_filters": applied_tags}

        # 1. OUT OF SCOPE
        if intent == "out_of_scope":
            return {
                "answer": self._out_of_scope_answer(data_source),
                "engine": "local_nlp",
                "intent": "out_of_scope",
                "confidence": confidence_pct,
                "entities": entities,
                "data_source": data_source,
                "filtered_slice_summary": slice_summary,
                "disclaimer": "Bộ lọc độ tin cậy Local NLP (< 22%) ngăn trả lời ngoài phạm vi.",
            }

        # 2. HELP / CAPABILITIES
        if intent == "help_capabilities":
            answer = (
                "Tôi là **Trợ lý AI Fintech Affiliate** (kiến trúc lai Local NLP + Grounded Gemini LLM). "
                "Tôi có thể giúp bạn phân tích trực tiếp từ dữ liệu hiện hành:\n"
                "- **Doanh thu & KPI:** Doanh thu GMV, hoa hồng, lợi nhuận hoạt động (trước thuế), ROI (hỗ trợ lọc riêng từng sàn và từng tháng).\n"
                "- **Top sản phẩm & Tối ưu chiến dịch:** Tìm sản phẩm ngôi sao, phát hiện sản phẩm đốt tiền Ads / ROI thấp / CR thấp.\n"
                "- **So sánh sàn & Dự báo AI:** So sánh Shopee / Lazada / TikTok Shop và dự báo doanh thu tháng tới kèm R², MAE, RMSE.\n"
                "- **Thuế & Giả định What-If:** Tính tạm khấu trừ TNCN 5% + GTGT 5%, kiểm tra ngưỡng 1 tỷ/năm, mô phỏng mức hoa hồng hoặc cắt giảm chi phí Ads.\n"
                "- **Dữ liệu thật:** Thống kê quyết toán/hoàn tiền TikTok Shop và danh sách chiến dịch thực tế từ AccessTrade API."
            )
            return {
                "answer": answer,
                "engine": "local_nlp",
                "intent": intent,
                "confidence": confidence_pct,
                "entities": entities,
                "data_source": data_source,
                "filtered_slice_summary": slice_summary,
                "disclaimer": "Trợ lý AI Fintech Affiliate.",
            }

        # 3. WHAT-IF SIMULATION (works even if df is empty for tax amount scenarios!)
        if intent == "what_if":
            amount = entities.get("amount_vnd")
            pct = entities.get("percent")
            q_low = query.lower()

            # Scenario A: Annual commission tax simulation (e.g. "Nếu hoa hồng 1,2 tỷ thì thuế bao nhiêu?")
            if amount is not None and (
                any(w in q_low for w in ["thuế", "hoa hồng", "nộp", "ngưỡng", "khấu trừ"])
                or pct is None
            ):
                sim = compute_tax_simulation(total_commission=amount, months_count=12)
                slice_summary["what_if_tax"] = sim
                status_line = (
                    f"**VƯỢT NGƯỠNG {ANNUAL_COMMISSION_THRESHOLD:,} ₫/năm** → thuộc diện rà soát và quyết toán thuế cuối năm."
                    if sim["exceeds_threshold"]
                    else f"**CHƯA VƯỢT NGƯỠNG {ANNUAL_COMMISSION_THRESHOLD:,} ₫/năm** → phần đã tạm khấu trừ có thể được bù trừ/hoàn khi quyết toán."
                )
                answer = (
                    f"**Mô phỏng giả định Thuế cho mức Hoa hồng {_format_vnd(amount)}/năm:**\n"
                    f"- **Tạm khấu trừ TNCN ({int(PIT_WITHHOLDING_RATE * 100)}%):** {_format_vnd(sim['pit_withheld'])}\n"
                    f"- **Tạm khấu trừ GTGT ({int(VAT_WITHHOLDING_RATE * 100)}%):** {_format_vnd(sim['vat_withheld'])}\n"
                    f"- **Tổng tạm khấu trừ tại nguồn:** {_format_vnd(sim['total_withheld'])}\n"
                    f"- **Hoa hồng thực nhận sau khấu trừ:** {_format_vnd(sim['net_commission'])}\n"
                    f"- **Trạng thái ngưỡng 1 tỷ đồng/năm:** {status_line}\n\n"
                    f"*Lưu ý: {SIMULATION_DISCLAIMER}*"
                )
                return {
                    "answer": answer,
                    "engine": "local_nlp",
                    "intent": intent,
                    "confidence": confidence_pct,
                    "entities": entities,
                    "data_source": data_source,
                    "filtered_slice_summary": slice_summary,
                    "disclaimer": SIMULATION_DISCLAIMER,
                }

            # Scenario B: Ad cost reduction / optimization simulation on active df
            if pct is not None and not filtered_df.empty:
                kpis = compute_kpis(filtered_df)
                cur_ads = kpis["total_ad_cost"]
                cur_comm = kpis["total_commission"]
                cur_profit = kpis["total_profit"]
                cur_roi = kpis["avg_roi"]

                if cur_ads <= 0:
                    answer = (
                        f"Dữ liệu hiện tại{scope_note} đang có **Chi phí Ads = 0 ₫**, "
                        f"nên chưa thể tính mức tiết kiệm khi giảm {pct:g}% chi phí Ads. "
                        f"Hãy nhập **Chi phí Ads bổ sung** ở Sidebar hoặc chuyển sang chế độ Mô phỏng."
                    )
                else:
                    saved_ads = cur_ads * (pct / 100.0)
                    new_ads = max(0.0, cur_ads - saved_ads)
                    new_profit = cur_comm - new_ads
                    new_roi = round(cur_comm / new_ads, 2) if new_ads > 0 else 0.0
                    slice_summary["what_if_ads"] = {
                        "reduction_pct": pct,
                        "current_ad_cost": int(round(cur_ads)),
                        "saved_ad_cost": int(round(saved_ads)),
                        "new_ad_cost": int(round(new_ads)),
                        "current_profit": int(round(cur_profit)),
                        "new_profit": int(round(new_profit)),
                        "current_roi": cur_roi,
                        "new_roi": new_roi,
                    }
                    answer = (
                        f"**Mô phỏng giả định giảm {pct:g}% Chi phí Ads{scope_note}:**\n"
                        f"- **Chi phí Ads hiện tại:** {_format_vnd(cur_ads)} → **Sau giảm:** {_format_vnd(new_ads)} (tiết kiệm **{_format_vnd(saved_ads)}**)\n"
                        f"- **Lợi nhuận hoạt động (trước thuế):** {_format_vnd(cur_profit)} → **{_format_vnd(new_profit)}** (tăng **+{_format_vnd(saved_ads)}**)\n"
                        f"- **ROI trung bình:** {cur_roi:.2f}x → **{new_roi:.2f}x**"
                    )
                return {
                    "answer": answer,
                    "engine": "local_nlp",
                    "intent": intent,
                    "confidence": confidence_pct,
                    "entities": entities,
                    "data_source": data_source,
                    "filtered_slice_summary": slice_summary,
                    "disclaimer": "Mô phỏng giả định tính trực tiếp trên tập dữ liệu đang lọc.",
                }

        # 4. ACCESSTRADE LIVE CAMPAIGNS (works even when transactions df is empty!)
        if intent == "accesstrade_campaigns":
            live_meta = extra_context.get("live_accesstrade")
            if not live_meta:
                answer = (
                    "Hiện bạn đang ở nguồn dữ liệu **" + data_source + "**. "
                    "Hãy chuyển sang chế độ **Live API (AccessTrade)** ở mục Nguồn Dữ Liệu trên Sidebar "
                    "để xem trạng thái kết nối thực tế và danh sách chiến dịch hoa hồng đang mở trên AccessTrade."
                )
            else:
                campaigns = live_meta.get("campaigns", [])
                kw = entities.get("campaign_keyword")
                matched = campaigns
                if kw and campaigns:
                    kw_low = kw.lower()
                    filtered_c = [
                        c for c in campaigns
                        if kw_low in str(c.get("campaign_name", "")).lower()
                        or kw_low in str(c.get("merchant", "")).lower()
                        or kw_low in str(c.get("category", "")).lower()
                    ]
                    if filtered_c:
                        matched = filtered_c

                status_txt = (
                    f"HTTP {live_meta.get('http_status') or 200} ({live_meta.get('response_time_ms', 0):.0f} ms)"
                    if live_meta.get("connected")
                    else "Offline / Fallback Cache"
                )
                lines = [
                    "**Trạng thái AccessTrade Live API & Chiến dịch thực tế:**",
                    f"- **Trạng thái kết nối:** {status_txt}",
                    f"- **Thông báo:** {live_meta.get('message', '')}",
                    f"- **Tổng chiến dịch đang mở:** {live_meta.get('campaigns_count', len(campaigns)):,} chiến dịch | **Đơn hàng thật:** {live_meta.get('transactions_count', 0):,} đơn",
                ]
                if matched:
                    filter_title = f" (lọc theo từ khóa '{kw}')" if kw and len(matched) < len(campaigns) else ""
                    lines.append(f"\n**Một số chiến dịch nổi bật{filter_title}:**")
                    for c in matched[:5]:
                        lines.append(
                            f"- **{c.get('campaign_name', 'N/A')}** ({c.get('merchant', '')} · {c.get('category', '')}) — "
                            f"Hoa hồng: **{c.get('commission', 'Theo chính sách')}** ({c.get('status', '')})"
                        )
                slice_summary["accesstrade"] = {
                    "connected": live_meta.get("connected"),
                    "campaigns_count": live_meta.get("campaigns_count", len(campaigns)),
                    "transactions_count": live_meta.get("transactions_count", 0),
                    "matched_count": len(matched),
                }
                answer = "\n".join(lines)

            return {
                "answer": answer,
                "engine": "local_nlp",
                "intent": intent,
                "confidence": confidence_pct,
                "entities": entities,
                "data_source": data_source,
                "filtered_slice_summary": slice_summary,
                "disclaimer": "Dữ liệu lấy từ AccessTrade Live Connector.",
            }

        # 5. TIKTOK SHOP SETTLEMENT & REFUND STATS
        if intent == "tiktok_settlement":
            upload_summary = extra_context.get("upload_summary")
            if upload_summary:
                total_rows = int(upload_summary.get("total_rows", 0))
                settled = int(upload_summary.get("settled_count", 0))
                refunded_orders = int(upload_summary.get("refunded_orders_count", 0))
                refunded_items = int(upload_summary.get("refunded_items_total", 0))
                pending = int(upload_summary.get("pending_or_other_count", 0))
                refund_rate = (refunded_orders / total_rows * 100.0) if total_rows > 0 else 0.0
                avg_days = upload_summary.get("avg_settlement_days")
                avg_days_txt = f"{avg_days} ngày" if avg_days is not None else "Không có cột ngày quyết toán trong file"

                slice_summary["tiktok_settlement"] = {
                    "total_rows": total_rows,
                    "settled_count": settled,
                    "refunded_orders_count": refunded_orders,
                    "refunded_items_total": refunded_items,
                    "refund_rate_pct": round(refund_rate, 2),
                    "avg_settlement_days": avg_days,
                }
                answer = (
                    f"**Thống kê Quyết toán & Hoàn tiền TikTok Shop (`{upload_summary.get('source_filename', '')}`):**\n"
                    f"- **Tổng dòng đơn đã đọc:** {total_rows:,} đơn\n"
                    f"- **Đơn Đã quyết toán:** {settled:,} đơn (Tổng GMV: {_format_vnd(upload_summary.get('total_gmv', 0))} · Hoa hồng: {_format_vnd(upload_summary.get('total_commission', 0))})\n"
                    f"- **Đơn hoàn tiền / hủy:** {refunded_orders:,} đơn ({refund_rate:.1f}% · tổng **{refunded_items:,}** món hoàn tiền)\n"
                    f"- **Đơn đang chờ / trạng thái khác:** {pending:,} đơn\n"
                    f"- **Thời gian quyết toán trung bình:** {avg_days_txt}"
                )
            elif df is not None and not df.empty and "settlement_status" in df.columns:
                total_r = len(df)
                ref_items = int(df["refunded_items"].sum()) if "refunded_items" in df.columns else 0
                kpis = compute_kpis(df)
                answer = (
                    f"**Thống kê Quyết toán TikTok Shop (trên dữ liệu đang hiển thị):**\n"
                    f"- **Số dòng đơn đang hiển thị:** {total_r:,} đơn\n"
                    f"- **Tổng hoa hồng:** {_format_vnd(kpis['total_commission'])}\n"
                    f"- **Tổng số món hoàn tiền:** {ref_items:,} món"
                )
            else:
                answer = (
                    "Thống kê quyết toán & hoàn tiền chỉ áp dụng khi bạn tải tệp đối soát thật ở chế độ "
                    "**Upload Dữ liệu Thật (Excel/CSV)** trên thanh Sidebar."
                )

            return {
                "answer": answer,
                "engine": "local_nlp",
                "intent": intent,
                "confidence": confidence_pct,
                "entities": entities,
                "data_source": data_source,
                "filtered_slice_summary": slice_summary,
                "disclaimer": "Dữ liệu trích xuất trực tiếp từ tệp TikTok Shop đã tải lên.",
            }

        # 6. TAX & LEGAL (uses config/tax_config.py directly; handles both populated and empty df)
        if intent == "tax_legal":
            target_df = filtered_df if not filtered_df.empty else df
            total_comm = float(target_df["commission"].sum()) if (target_df is not None and not target_df.empty and "commission" in target_df.columns) else 0.0
            months_count = int(target_df["month"].dropna().nunique()) if (target_df is not None and not target_df.empty and "month" in target_df.columns) else 0
            sim = compute_tax_simulation(total_commission=total_comm, months_count=months_count)
            slice_summary["tax_simulation"] = sim

            pit_pct = int(round(PIT_WITHHOLDING_RATE * 100))
            vat_pct = int(round(VAT_WITHHOLDING_RATE * 100))
            threshold_status = (
                f"**ĐÃ VƯỢT** ngưỡng {ANNUAL_COMMISSION_THRESHOLD:,} ₫/năm"
                if sim["exceeds_threshold"]
                else f"**CHƯA VƯỢT** ngưỡng {ANNUAL_COMMISSION_THRESHOLD:,} ₫/năm (phần tạm khấu trừ có thể được bù trừ/hoàn khi quyết toán nếu cả năm ≤ 1 tỷ)"
            )
            lines = [
                f"**Ước tính Thuế TNCN & GTGT{scope_note} (Kỳ đang lọc: {months_count} tháng):**",
                f"- **Tổng Hoa hồng (cơ sở tính thuế, không tính trên GMV):** {_format_vnd(sim['total_commission'])}",
                f"- **Tạm khấu trừ TNCN {pit_pct}%:** {_format_vnd(sim['pit_withheld'])}",
                f"- **Tạm khấu trừ GTGT {vat_pct}%:** {_format_vnd(sim['vat_withheld'])}",
                f"- **Hoa hồng thực nhận (sau trừ TNCN & GTGT):** {_format_vnd(sim['net_commission'])}",
                f"- **So sánh ngưỡng 1 tỷ đồng/năm:** {threshold_status}",
            ]
            if sim["annualized_estimate"] is not None:
                early_tag = " *(cảnh báo sớm — chỉ mang tính tham khảo, chưa vượt ngưỡng thực tế)*" if sim["early_warning"] else " *(ước tính tham khảo)*"
                lines.append(
                    f"- **Ước tính quy đổi 12 tháng (từ {months_count} tháng):** ~{_format_vnd(sim['annualized_estimate'])}/năm{early_tag}"
                )
            lines.append(
                f"\n**Căn cứ pháp lý:** {LEGAL_SOURCES['pit_law']}; {LEGAL_SOURCES['decree_68']} & {LEGAL_SOURCES['decree_141']}; "
                f"{LEGAL_SOURCES['official_letter']}; {LEGAL_SOURCES['ecommerce_law']}."
            )
            lines.append(f"*{SIMULATION_DISCLAIMER}*")

            return {
                "answer": "\n".join(lines),
                "engine": "local_nlp",
                "intent": intent,
                "confidence": confidence_pct,
                "entities": entities,
                "data_source": data_source,
                "filtered_slice_summary": slice_summary,
                "disclaimer": SIMULATION_DISCLAIMER,
            }

        # Guard for remaining data-dependent intents
        if filtered_df.empty:
            return {
                "answer": (
                    f"Hiện tại không có dữ liệu giao dịch phù hợp{scope_note} để trả lời câu hỏi này. "
                    f"Vui lòng kiểm tra bộ lọc trên Sidebar hoặc chọn nguồn dữ liệu khác."
                ),
                "engine": "local_nlp",
                "intent": intent,
                "confidence": confidence_pct,
                "entities": entities,
                "data_source": data_source,
                "filtered_slice_summary": slice_summary,
                "disclaimer": "Dữ liệu được trích xuất trực tiếp từ Dashboard hiện tại.",
            }

        kpis = compute_kpis(filtered_df)
        plat_summary = aggregate_by_platform(filtered_df)
        filtered_month_summary = aggregate_by_month(filtered_df)
        top_prods = get_top_products(filtered_df, top_n=5)
        slice_summary["kpis"] = kpis

        # 7. OVERVIEW REVENUE / KPIs
        if intent == "overview_revenue":
            cr_text = f"{kpis['conversion_rate']:.2f}%" if kpis["total_clicks"] > 0 else "N/A (file sàn không xuất clicks)"
            roi_text = f"{kpis['avg_roi']:.2f}x" if kpis["total_ad_cost"] > 0 else "N/A (chưa có chi phí Ads)"
            answer = (
                f"**Báo cáo Doanh thu & Lợi nhuận{scope_note}:**\n"
                f"- **Tổng doanh thu (GMV):** {_format_vnd(kpis['total_revenue'])}\n"
                f"- **Tổng hoa hồng nhận được:** {_format_vnd(kpis['total_commission'])}\n"
                f"- **Tổng chi phí quảng cáo:** {_format_vnd(kpis['total_ad_cost'])}\n"
                f"- **Lợi nhuận hoạt động (trước thuế):** {_format_vnd(kpis['total_profit'])}\n"
                f"- **Hệ số ROI trung bình:** {roi_text}\n"
                f"- **Tổng đơn hàng:** {kpis['total_orders']:,} đơn (Tỷ lệ chuyển đổi CR: {cr_text})"
            )

        # 8. TOP PRODUCTS
        elif intent == "top_products":
            if not top_prods.empty:
                lines = [f"**Top sản phẩm hiệu quả nhất{scope_note}:**"]
                for idx, (_, r) in enumerate(top_prods.head(5).iterrows(), 1):
                    roi_str = f" · ROI: {r['roi']:.2f}x" if r.get("ad_cost", 0) > 0 else ""
                    lines.append(
                        f"{idx}. **{r['product_name']}** ({r['platform']}) — "
                        f"GMV: {_format_vnd(r['revenue'])} · Hoa hồng: {_format_vnd(r['commission'])}{roi_str}"
                    )
                slice_summary["top_products"] = top_prods.head(5).to_dict(orient="records")
                answer = "\n".join(lines)
            else:
                answer = "Chưa có đủ dữ liệu sản phẩm để xếp hạng."

        # 9. PLATFORM COMPARISON
        elif intent == "platform_compare":
            comp_df = df if len(entities["platforms"]) >= 2 else filtered_df
            comp_plat = aggregate_by_platform(comp_df)
            if len(entities["platforms"]) >= 2 and not comp_plat.empty:
                allowed = {p.lower() for p in entities["platforms"]}
                sub_p = comp_plat[comp_plat["platform"].str.lower().isin(allowed)]
                if not sub_p.empty:
                    comp_plat = sub_p

            if not comp_plat.empty:
                lines = [f"**So sánh hiệu quả giữa các sàn TMĐT{scope_note}:**"]
                for _, r in comp_plat.iterrows():
                    roi_str = f"{r['roi']:.2f}x" if r.get("ad_cost", 0) > 0 else "N/A"
                    lines.append(
                        f"- **{r['platform']}:** GMV: {_format_vnd(r['revenue'])} | "
                        f"Hoa hồng: {_format_vnd(r['commission'])} | "
                        f"Lợi nhuận hoạt động (trước thuế): {_format_vnd(r['profit'])} | ROI: {roi_str}"
                    )
                top_p = comp_plat.iloc[0]
                lines.append(f"\n**Nhận xét:** Sàn **{top_p['platform']}** đang dẫn đầu về doanh thu GMV trong tập dữ liệu đang xem.")
                slice_summary["platform_compare"] = comp_plat.to_dict(orient="records")
                answer = "\n".join(lines)
            else:
                answer = "Chưa có dữ liệu nền tảng để so sánh."

        # 10. FORECAST (AI Linear Regression)
        elif intent == "forecast":
            # Use platform-filtered monthly series if platform specified; ignore single-month filter for time-series forecast
            if entities.get("platform") and "platform" in df.columns:
                fc_df = df[df["platform"].astype(str).str.lower() == entities["platform"].lower()]
                fc_months = aggregate_by_month(fc_df)
                fc_scope = f" ({entities['platform']})"
            else:
                fc_months = month_summary if not month_summary.empty else filtered_month_summary
                fc_scope = ""

            forecast = train_and_forecast_monthly_revenue(fc_months)
            slice_summary["forecast"] = {k: v for k, v in forecast.items() if k != "history_df"}

            if forecast.get("success"):
                answer = (
                    f"**Dự báo Doanh thu Tháng Kế Tiếp{fc_scope} ({forecast['next_month']}):**\n"
                    f"- **Doanh thu dự báo (Linear Regression):** ~{_format_vnd(forecast['forecast_value'])}\n"
                    f"- **Xu hướng:** {forecast['trend_direction']} "
                    f"({'+' if forecast['monthly_trend_delta'] > 0 else ''}{_format_vnd(forecast['monthly_trend_delta'])}/tháng)\n"
                    f"- **Chỉ số đánh giá mô hình:** R² = **{forecast['r2']:.4f}** | "
                    f"MAE = **{_format_vnd(forecast['mae'])}** | RMSE = **{_format_vnd(forecast['rmse'])}**"
                )
            else:
                n_m = len(fc_months)
                answer = (
                    f"Cần tối thiểu 3 tháng dữ liệu lịch sử để huấn luyện mô hình Hồi quy tuyến tính "
                    f"(hiện có **{n_m} tháng**). Hãy chuyển sang chế độ **Mô phỏng (6 tháng)** để xem đầy đủ đồ thị dự báo AI."
                )

        # 11. CAMPAIGN OPTIMIZATION & AD-BURN ALERT
        elif intent == "campaign_optimize":
            recs = generate_recommendations(filtered_df, plat_summary, filtered_month_summary)
            burn_prods = _get_low_roi_ad_burn_products(filtered_df, top_n=3)
            lines = [f"**Phân tích Tối ưu Chiến dịch & Cảnh báo Chi phí Ads{scope_note}:**"]

            if not burn_prods.empty:
                lines.append("\n**Top sản phẩm có ROI thấp / chi phí Ads cao cần rà soát:**")
                for idx, (_, r) in enumerate(burn_prods.iterrows(), 1):
                    lines.append(
                        f"{idx}. **{r['product_name']}** ({r['platform']}) — "
                        f"Ads: {_format_vnd(r['ad_cost'])} · Hoa hồng: {_format_vnd(r['commission'])} · "
                        f"ROI: **{r['roi']:.2f}x**"
                    )
                slice_summary["low_roi_products"] = burn_prods.to_dict(orient="records")

            if recs:
                lines.append("\n**Đề xuất hành động từ Hệ luật chuyên gia:**")
                for idx, r in enumerate(recs[:3], 1):
                    lines.append(f"- **[{r['tag']}] {r['title']}:** {r['description']}")
                slice_summary["recommendations"] = recs[:3]

            answer = "\n".join(lines)

        else:
            answer = self._out_of_scope_answer(data_source)

        return {
            "answer": answer,
            "engine": "local_nlp",
            "intent": intent,
            "confidence": confidence_pct,
            "entities": entities,
            "data_source": data_source,
            "filtered_slice_summary": slice_summary,
            "disclaimer": "Dữ liệu được trích xuất trực tiếp từ Dashboard hiện tại.",
        }
