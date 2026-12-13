"""
Grounded Gemini LLM Assistant Module (Tier 3 — Hybrid Architecture)
Uses Python-verified anonymized aggregate context to reduce numeric hallucination
(giảm thiểu ảo giác số liệu — Data-Grounded), calls Gemini REST API directly via
`requests` (timeout=10s, zero heavy SDK dependencies), supports multi-turn context
(last 4 turns), and automatically falls back to Tier 1 Local NLP on missing key,
network failure, timeout, or any HTTP error.
"""

import os
import re
import json
import logging
from typing import Dict, Any, List, Optional, Tuple

import pandas as pd
import requests
from dotenv import load_dotenv

from services.metrics import compute_kpis
from services.analytics import aggregate_by_platform, aggregate_by_month, get_top_products
from services.recommendation import generate_recommendations
from ai.linear_regression import train_and_forecast_monthly_revenue
from ai.chatbot import AffiliateChatbotAssistant, _get_low_roi_ad_burn_products
from config.tax_config import (
    PIT_WITHHOLDING_RATE,
    VAT_WITHHOLDING_RATE,
    ANNUAL_COMMISSION_THRESHOLD,
    LEGAL_SOURCES,
    SIMULATION_DISCLAIMER,
    compute_tax_simulation,
)

logger = logging.getLogger(__name__)

_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(_PROJECT_ROOT, ".env"))

DEFAULT_GEMINI_MODEL = "gemini-3.5-flash-lite"
FALLBACK_GEMINI_MODELS = (
    "gemini-3.5-flash-lite",
    "gemini-3.5-flash",
    "gemini-flash-lite-latest",
    "gemini-2.5-flash",
    "gemini-2.5-flash-lite",
)
GEMINI_TIMEOUT_SECONDS = 10
GEMINI_ENDPOINT_TEMPLATE = (
    "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
)

SYSTEM_INSTRUCTION_VI = """Bạn là Trợ lý AI Phân tích Tài chính Fintech Affiliate chuyên nghiệp.

NGUYÊN TẮC BẮT BUỘC (GIẢM THIỂU ẢO GIÁC SỐ LIỆU — DATA-GROUNDED):
1. CHỈ được phép sử dụng ĐÚNG các con số tổng hợp đã được Python tính toán và xác thực trong khối JSON `VERIFIED_DATA_CONTEXT` đính kèm.
2. KHÔNG tự sáng tác, suy đoán hay bịa đặt bất kỳ số liệu doanh thu, hoa hồng, ROI, đơn hàng, chiến dịch hay con số thuế nào không có trong `VERIFIED_DATA_CONTEXT`.
3. Nếu người dùng hỏi thông tin không có trong `VERIFIED_DATA_CONTEXT` hoặc nằm ngoài phạm vi Affiliate/Fintech, hãy nói rõ ràng rằng hệ thống hiện chưa có dữ liệu đó và gợi ý câu hỏi liên quan đến dữ liệu hiện có.
4. Trình bày bằng tiếng Việt tự nhiên, ngắn gọn, sắc bén, dùng gạch đầu dòng rõ ràng, giữ chuẩn đơn vị VNĐ (₫), %, x.
5. Luôn dùng thuật ngữ "Lợi nhuận hoạt động (trước thuế)" cho chỉ số `profit`.
6. Khi trả lời bất kỳ nội dung nào liên quan đến thuế (TNCN 5%, GTGT 5%, ngưỡng 1 tỷ đồng/năm trên Tổng Hoa Hồng), luôn kèm câu nhắc: "Công cụ mô phỏng, không thay thế tư vấn thuế."
7. Nếu người dùng đặt câu hỏi nối tiếp (ví dụ: "Vậy tháng gần nhất của sàn đó thì sao?"), hãy dựa vào lịch sử trò chuyện và `VERIFIED_DATA_CONTEXT` (đặc biệt mục `by_platform`, `by_month` và `query_slice_verified`) để trả lời chính xác."""

# Privacy guard: strict blocklist of order identifiers & PII keys that must NEVER be sent to Gemini
_PII_BLOCKED_KEYS = frozenset({
    "order_id",
    "order_ids",
    "ma_don_hang",
    "customer_id",
    "customer_name",
    "buyer_id",
    "buyer_name",
    "buyer_username",
    "recipient_name",
    "email",
    "customer_email",
    "phone",
    "phone_number",
    "mobile",
    "sdt",
    "address",
    "shipping_address",
    "cccd",
    "cmnd",
    "id_card",
    "national_id",
    "tax_code",
    "mst",
    "bank_account",
    "account_number",
    "user_id",
    "creator_id",
    "publisher_id",
    "source_filename",
    "filename",
    "file_path",
})

_ALLOWED_UPLOAD_SUMMARY_KEYS = (
    "total_rows",
    "settled_count",
    "refunded_orders_count",
    "refunded_items_total",
    "pending_or_other_count",
    "total_gmv",
    "total_commission",
    "avg_settlement_days",
    "months",
    "only_settled_applied",
)

_PII_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_PII_PHONE_RE = re.compile(r"(?<!\d)(?:\+?84|0)(?:3|5|7|8|9)\d{8}(?!\d)")


def normalize_gemini_model(raw_model: Optional[str]) -> str:
    """Strips whitespace/quotes and removes leading 'models/' prefix to prevent 'models/models/...'."""
    model = (raw_model or "").strip().strip('"').strip("'").strip("/")
    while model.lower().startswith("models/"):
        model = model[7:].strip("/")
    return model or DEFAULT_GEMINI_MODEL


def get_gemini_config() -> Tuple[str, str]:
    """Reads GEMINI_API_KEY and GEMINI_MODEL from environment (.env loaded on demand)."""
    load_dotenv(os.path.join(_PROJECT_ROOT, ".env"), override=False)
    api_key = os.environ.get("GEMINI_API_KEY", "").strip().strip('"').strip("'")
    model = normalize_gemini_model(os.environ.get("GEMINI_MODEL", DEFAULT_GEMINI_MODEL))
    return api_key, model


def _build_candidate_models(primary_model: str) -> List[str]:
    """Builds deduplicated ordered list of Gemini models to try if HTTP 404 occurs."""
    candidates: List[str] = []
    for m in (primary_model, *FALLBACK_GEMINI_MODELS):
        norm = normalize_gemini_model(m)
        if norm not in candidates:
            candidates.append(norm)
    return candidates


def _extract_google_error_detail(resp: requests.Response) -> str:
    """Extracts sanitized short error detail from Google API JSON response (never includes API key)."""
    try:
        err = resp.json().get("error", {})
        status = err.get("status", "")
        msg = str(err.get("message", "")).strip()
        if status and msg:
            return f"{status}: {msg[:240]}"
        if msg:
            return msg[:240]
    except Exception:
        pass
    return f"HTTP {resp.status_code}"


def is_gemini_configured() -> bool:
    """Returns True if a non-empty GEMINI_API_KEY is available."""
    api_key, _ = get_gemini_config()
    return bool(api_key) and api_key != "your_gemini_api_key_here"


def _sanitize_for_llm(obj: Any) -> Any:
    """Recursively strips any order_id or PII keys and masks accidental email/phone patterns."""
    if isinstance(obj, dict):
        cleaned: Dict[str, Any] = {}
        for k, v in obj.items():
            key_norm = str(k).strip().lower()
            if key_norm in _PII_BLOCKED_KEYS or "order_id" in key_norm or "customer" in key_norm:
                continue
            cleaned[k] = _sanitize_for_llm(v)
        return cleaned
    if isinstance(obj, list):
        return [_sanitize_for_llm(item) for item in obj]
    if isinstance(obj, str):
        text = _PII_EMAIL_RE.sub("[REDACTED_EMAIL]", obj)
        text = _PII_PHONE_RE.sub("[REDACTED_PHONE]", text)
        return text
    return obj


def _clean_records(records: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Converts numpy/pandas scalars cleanly for JSON serialization and strips PII keys."""
    cleaned = []
    for row in records:
        item = {}
        for k, v in row.items():
            key_norm = str(k).strip().lower()
            if key_norm in _PII_BLOCKED_KEYS or "order_id" in key_norm or "customer" in key_norm:
                continue
            if hasattr(v, "item"):
                item[k] = v.item()
            elif pd.isna(v):
                item[k] = None
            else:
                item[k] = v
        cleaned.append(item)
    return cleaned


def build_verified_context(
    df: pd.DataFrame,
    data_source: str = "Mô phỏng (6 tháng)",
    extra_context: Optional[Dict[str, Any]] = None,
    local_result: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Computes 100% of metrics, summaries, recommendations, forecast, tax simulation,
    and external source stats in Python and packs them into a compact JSON-serializable dict.
    """
    extra_context = extra_context or {}
    has_df = df is not None and not df.empty

    kpis = compute_kpis(df) if has_df else compute_kpis(pd.DataFrame())
    kpis_out = dict(kpis)
    kpis_out["profit_label"] = "Lợi nhuận hoạt động (trước thuế)"
    kpis_out["conversion_rate_display"] = (
        f"{kpis['conversion_rate']:.2f}%"
        if kpis["total_clicks"] > 0
        else "N/A (file sàn không xuất clicks)"
    )

    plat_df = aggregate_by_platform(df) if has_df else pd.DataFrame()
    month_df = aggregate_by_month(df) if has_df else pd.DataFrame()
    top_prods = get_top_products(df, top_n=5, sort_by="revenue") if has_df else pd.DataFrame()
    low_roi_prods = _get_low_roi_ad_burn_products(df, top_n=3) if has_df else pd.DataFrame()
    recs = generate_recommendations(df, plat_df, month_df) if has_df else []

    # Linear Regression forecast
    fc_raw = train_and_forecast_monthly_revenue(month_df)
    forecast_out = {k: v for k, v in fc_raw.items() if k != "history_df"}

    # Centralized Tax Simulation (config/tax_config.py)
    total_comm = float(kpis["total_commission"])
    months_count = int(len(month_df)) if not month_df.empty else 0
    tax_sim = compute_tax_simulation(total_commission=total_comm, months_count=months_count)
    tax_out = {
        **tax_sim,
        "pit_rate_pct": int(round(PIT_WITHHOLDING_RATE * 100)),
        "vat_rate_pct": int(round(VAT_WITHHOLDING_RATE * 100)),
        "annual_threshold_vnd": ANNUAL_COMMISSION_THRESHOLD,
        "basis": "commission (Tổng Hoa Hồng, không tính trên GMV)",
        "legal_sources": LEGAL_SOURCES,
        "disclaimer": SIMULATION_DISCLAIMER,
    }

    context: Dict[str, Any] = {
        "data_source": data_source,
        "record_count": int(len(df)) if has_df else 0,
        "available_months": month_df["month"].tolist() if not month_df.empty else [],
        "kpis": kpis_out,
        "by_platform": _clean_records(plat_df.to_dict(orient="records")) if not plat_df.empty else [],
        "by_month": _clean_records(month_df.to_dict(orient="records")) if not month_df.empty else [],
        "top_5_products": _clean_records(top_prods.to_dict(orient="records")) if not top_prods.empty else [],
        "top_3_low_roi_ad_burn_products": _clean_records(low_roi_prods.to_dict(orient="records")) if not low_roi_prods.empty else [],
        "recommendations": [
            {"tag": r.get("tag"), "title": r.get("title"), "description": r.get("description")}
            for r in recs[:5]
        ],
        "forecast": forecast_out,
        "tax_simulation": tax_out,
    }

    # Platform x Month breakdown (compact) so follow-ups like "Shopee tháng gần nhất" are exact
    if has_df and "platform" in df.columns and "month" in df.columns:
        pm = (
            df.groupby(["platform", "month"], as_index=False)
            .agg(
                revenue=("revenue", "sum"),
                commission=("commission", "sum"),
                ad_cost=("ad_cost", "sum"),
                profit=("profit", "sum"),
                orders=("orders", "sum"),
            )
            .sort_values(by=["month", "revenue"], ascending=[False, False])
            .head(24)
        )
        context["by_platform_and_month"] = _clean_records(pm.to_dict(orient="records"))

    # TikTok Shop / uploaded file anonymized aggregate summary only (no filename, order_id, or PII)
    upload_summary = extra_context.get("upload_summary")
    if isinstance(upload_summary, dict) and upload_summary:
        context["tiktok_upload_summary"] = {
            k: upload_summary[k]
            for k in _ALLOWED_UPLOAD_SUMMARY_KEYS
            if k in upload_summary
        }

    # AccessTrade Live API summary & compact top campaigns if present
    live_meta = extra_context.get("live_accesstrade")
    if live_meta:
        campaigns_compact = [
            {
                "campaign_name": c.get("campaign_name"),
                "merchant": c.get("merchant"),
                "category": c.get("category"),
                "commission": c.get("commission"),
                "status": c.get("status"),
            }
            for c in live_meta.get("campaigns", [])[:15]
        ]
        context["accesstrade_live"] = {
            "connected": live_meta.get("connected"),
            "http_status": live_meta.get("http_status"),
            "response_time_ms": live_meta.get("response_time_ms"),
            "campaigns_count": live_meta.get("campaigns_count", 0),
            "transactions_count": live_meta.get("transactions_count", 0),
            "message": live_meta.get("message", ""),
            "sample_campaigns": campaigns_compact,
        }

    # Embed Tier 1 entity-filtered calculation so Gemini receives exact slice numbers
    if local_result:
        context["query_slice_verified"] = {
            "detected_intent": local_result.get("intent"),
            "extracted_entities": {
                k: v for k, v in (local_result.get("entities") or {}).items()
                if k != "available_months"
            },
            "verified_slice_numbers": local_result.get("filtered_slice_summary", {}),
            "local_verified_answer": local_result.get("answer", ""),
        }

    return _sanitize_for_llm(context)


def _build_gemini_contents(
    query: str,
    verified_context: Dict[str, Any],
    chat_history: Optional[List[Dict[str, Any]]] = None,
) -> List[Dict[str, Any]]:
    """Builds Gemini REST API contents including up to 4 recent turns plus grounded context."""
    contents: List[Dict[str, Any]] = []

    # Include up to last 4 conversation turns (8 messages max, skipping initial greeting if needed)
    if chat_history:
        recent = [
            m for m in chat_history
            if m.get("role") in ("user", "assistant") and m.get("content")
        ][-8:]
        for msg in recent:
            role = "user" if msg["role"] == "user" else "model"
            contents.append({
                "role": role,
                "parts": [{"text": str(msg["content"])[:1500]}],
            })

    context_json = json.dumps(verified_context, ensure_ascii=False, default=str)
    user_payload = (
        f"VERIFIED_DATA_CONTEXT (100% tính sẵn bởi Python — chỉ dùng số liệu từ đây):\n"
        f"```json\n{context_json}\n```\n\n"
        f"CÂU HỎI CỦA NGƯỜI DÙNG:\n{query}"
    )
    contents.append({"role": "user", "parts": [{"text": user_payload}]})
    return contents


def _make_fallback_result(local_result: Dict[str, Any], reason: str) -> Dict[str, Any]:
    """Converts a Tier 1 Local NLP response into a structured auto-fallback response."""
    out = dict(local_result)
    out["engine"] = "local_fallback"
    out["fallback_reason"] = reason
    out["model"] = None
    return out


def answer_with_hybrid_ai(
    query: str,
    df: pd.DataFrame,
    month_summary: Optional[pd.DataFrame] = None,
    data_source: str = "Mô phỏng (6 tháng)",
    extra_context: Optional[Dict[str, Any]] = None,
    chat_history: Optional[List[Dict[str, Any]]] = None,
    use_llm: bool = False,
    chatbot: Optional[AffiliateChatbotAssistant] = None,
    api_key: Optional[str] = None,
    model: Optional[str] = None,
    timeout: int = GEMINI_TIMEOUT_SECONDS,
) -> Dict[str, Any]:
    """
    2-Tier Hybrid Chatbot entry point (Offline-first by default):
      1. Always executes Tier 1 Local NLP & Entity Engine first (deterministic Python facts).
      2. Only when `use_llm=True` (explicit user opt-in) and Gemini API key is configured,
         calls Gemini REST API with anonymized aggregate `VERIFIED_DATA_CONTEXT`
         (giảm thiểu ảo giác số liệu — Data-Grounded) + up to 4 recent turns (timeout=10s).
      3. Automatically falls back to Tier 1 Local NLP (`engine="local_fallback"`) on any error.
    """
    bot = chatbot or AffiliateChatbotAssistant()
    local_result = bot.answer_query(
        query=query,
        df=df,
        month_summary=month_summary,
        data_source=data_source,
        extra_context=extra_context,
    )

    if not use_llm:
        local_result["fallback_reason"] = None
        local_result["model"] = None
        return local_result

    env_key, env_model = get_gemini_config()
    effective_key = (api_key if api_key is not None else env_key).strip().strip('"').strip("'")
    primary_model = normalize_gemini_model(model if model is not None else env_model)

    if not effective_key or effective_key == "your_gemini_api_key_here":
        return _make_fallback_result(
            local_result,
            "Chưa cấu hình GEMINI_API_KEY trong file .env",
        )

    verified_context = build_verified_context(
        df=df,
        data_source=data_source,
        extra_context=extra_context,
        local_result=local_result,
    )
    contents = _build_gemini_contents(
        query=query,
        verified_context=verified_context,
        chat_history=chat_history,
    )

    payload = {
        "system_instruction": {"parts": [{"text": SYSTEM_INSTRUCTION_VI}]},
        "contents": contents,
        "generationConfig": {
            "temperature": 0.2,
            "maxOutputTokens": 900,
        },
    }

    candidate_models = _build_candidate_models(primary_model)
    last_reason = "Gemini API lỗi máy chủ (HTTP 404)"

    for idx, cand_model in enumerate(candidate_models):
        url = GEMINI_ENDPOINT_TEMPLATE.format(model=cand_model)
        try:
            resp = requests.post(
                url,
                params={"key": effective_key},
                json=payload,
                headers={"Content-Type": "application/json"},
                timeout=timeout,
            )
        except requests.Timeout:
            logger.warning("[Gemini API] Model '%s' timed out (>%ss).", cand_model, timeout)
            print(f"[Gemini API] Model '{cand_model}' timed out (>{timeout}s) -> Fallback Local NLP")
            return _make_fallback_result(
                local_result,
                f"Gemini API quá thời gian chờ (>{timeout}s)",
            )
        except requests.RequestException as exc:
            logger.warning("[Gemini API] Network error on model '%s': %s", cand_model, exc.__class__.__name__)
            print(f"[Gemini API] Network error on model '{cand_model}': {exc.__class__.__name__} -> Fallback Local NLP")
            return _make_fallback_result(
                local_result,
                "Không thể kết nối mạng tới Gemini API",
            )

        if resp.status_code == 404:
            detail = _extract_google_error_detail(resp)
            has_next = idx + 1 < len(candidate_models)
            next_hint = f" -> Thử model dự phòng '{candidate_models[idx + 1]}'" if has_next else " -> Fallback Local NLP"
            logger.warning("[Gemini API] HTTP 404 on model '%s': %s", cand_model, detail)
            print(f"[Gemini API] HTTP 404 trên model '{cand_model}': {detail}{next_hint}")
            last_reason = f"Model Gemini không khả dụng (HTTP 404)"
            continue

        if resp.status_code != 200:
            detail = _extract_google_error_detail(resp)
            logger.warning("[Gemini API] HTTP %s on model '%s': %s", resp.status_code, cand_model, detail)
            print(f"[Gemini API] HTTP {resp.status_code} trên model '{cand_model}': {detail} -> Fallback Local NLP")
            reason_map = {
                400: "Yêu cầu Gemini API không hợp lệ (HTTP 400)",
                401: "GEMINI_API_KEY không hợp lệ (HTTP 401)",
                403: "GEMINI_API_KEY bị từ chối quyền truy cập (HTTP 403)",
                429: "Gemini API vượt giới hạn lượt gọi (HTTP 429)",
            }
            reason = reason_map.get(resp.status_code, f"Gemini API lỗi máy chủ (HTTP {resp.status_code})")
            return _make_fallback_result(local_result, reason)

        try:
            body = resp.json()
            candidates = body.get("candidates") or []
            parts = candidates[0].get("content", {}).get("parts", []) if candidates else []
            llm_text = "".join(str(p.get("text", "")) for p in parts).strip()
        except (ValueError, KeyError, IndexError, TypeError):
            llm_text = ""

        if not llm_text:
            logger.warning("[Gemini API] Model '%s' returned empty text payload.", cand_model)
            return _make_fallback_result(
                local_result,
                "Gemini API không trả về nội dung văn bản hợp lệ",
            )

        return {
            "answer": llm_text,
            "engine": "gemini_grounded",
            "model": cand_model,
            "intent": local_result.get("intent"),
            "confidence": local_result.get("confidence"),
            "entities": local_result.get("entities", {}),
            "data_source": data_source,
            "fallback_reason": None,
            "disclaimer": "Gemini Grounded AI — Số liệu xác thực bởi Python.",
        }

    return _make_fallback_result(local_result, last_reason)
