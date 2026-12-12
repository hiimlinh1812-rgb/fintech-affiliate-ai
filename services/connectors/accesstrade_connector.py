"""
AccessTrade Live API Connector
Connects over HTTPS to AccessTrade Vietnam Publisher API v1 using Token auth from .env.
Supports:
  - Endpoint 1: GET /v1/campaigns (with fallback /v1/offers_informations)
  - Endpoint 2: GET /v1/transactions (90-day ISO 8601 window)
Includes 10s timeout, graceful error handling, empty-order new-account status,
and in-memory Fallback Cache when offline.
"""

import os
import time
import logging
from datetime import datetime, timedelta, timezone
from typing import Dict, Any, List, Optional, Tuple

import pandas as pd
import requests
from dotenv import load_dotenv

from services.data_cleaner import clean_and_normalize, STANDARD_COLUMNS

logger = logging.getLogger(__name__)

# Load environment variables from project root .env (if present)
_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
load_dotenv(os.path.join(_PROJECT_ROOT, ".env"))

ACCESSTRADE_BASE_URL = os.environ.get("ACCESSTRADE_API_BASE_URL", "https://api.accesstrade.vn/v1").rstrip("/")
DEFAULT_TIMEOUT_SECONDS = 10

# In-memory Fallback Cache for offline resilience
_FALLBACK_CACHE: Dict[str, Any] = {
    "campaigns": [],
    "transactions": [],
    "last_synced_at": None,
}


def get_accesstrade_api_key() -> str:
    """Reads ACCESSTRADE_API_KEY from environment (.env loaded on demand)."""
    load_dotenv(os.path.join(_PROJECT_ROOT, ".env"), override=False)
    return os.environ.get("ACCESSTRADE_API_KEY", "").strip()


def _extract_commission_display(item: Dict[str, Any]) -> str:
    """Extracts a human-readable commission rate/policy summary from AccessTrade campaign JSON."""
    policies = item.get("commission_policies") or item.get("commission_policy")
    if isinstance(policies, list) and policies:
        parts = []
        for pol in policies[:2]:
            if isinstance(pol, dict):
                val = (
                    pol.get("result_value")
                    or pol.get("commission")
                    or pol.get("reward")
                    or pol.get("value")
                    or pol.get("rate")
                )
                reward_type = pol.get("reward_type") or pol.get("type") or ""
                if val is not None and str(val).strip() != "":
                    if str(reward_type) in ("1", "percent", "%") or (isinstance(val, (int, float)) and 0 < val <= 100):
                        parts.append(f"{val}%")
                    else:
                        try:
                            parts.append(f"{int(float(val)):,} ₫")
                        except (ValueError, TypeError):
                            parts.append(str(val))
            elif pol:
                parts.append(str(pol))
        if parts:
            return " / ".join(dict.fromkeys(parts))
    elif isinstance(policies, str) and policies.strip():
        return policies.strip()[:60]

    for key in ("max_com", "commission_rate", "commission", "reward"):
        val = item.get(key)
        if val is not None and str(val).strip() != "":
            s = str(val).strip()
            if "%" in s or "₫" in s or "VND" in s.upper():
                return s
            try:
                num = float(s)
                if 0 < num <= 100:
                    return f"{num:g}%"
                return f"{int(round(num)):,} ₫"
            except ValueError:
                return s[:50]

    return "Theo chính sách chiến dịch"


def _normalize_campaign(item: Dict[str, Any]) -> Dict[str, Any]:
    """Normalizes a raw AccessTrade campaign/offer dict into standard display columns."""
    raw_status = item.get("status")
    if raw_status in (1, "1", "active", "running", "APPROVED", "approved", True):
        status_label = "Đang chạy"
    elif raw_status in (0, "0", "inactive", "paused", "EXPIRED", False):
        status_label = "Tạm dừng"
    elif raw_status:
        status_label = str(raw_status)
    else:
        status_label = "Đang chạy"

    approval = item.get("approval")
    if approval and str(approval).lower() == "successful":
        status_label = "Đã duyệt · Đang chạy"

    category = (
        item.get("category")
        or item.get("category_name")
        or item.get("sub_category")
        or "Đa ngành"
    )
    if isinstance(category, dict):
        category = category.get("name") or category.get("title") or "Đa ngành"

    return {
        "campaign_id": str(item.get("id") or item.get("campaign_id") or ""),
        "campaign_name": str(item.get("name") or item.get("campaign_name") or item.get("title") or "Chiến dịch AccessTrade").strip(),
        "merchant": str(item.get("merchant") or item.get("merchant_name") or item.get("brand") or "AccessTrade").strip(),
        "category": str(category).strip(),
        "commission": _extract_commission_display(item),
        "status": status_label,
        "start_date": str(item.get("start_time") or item.get("start_date") or "")[:10],
        "end_date": str(item.get("end_time") or item.get("end_date") or "Không giới hạn")[:15],
        "url": str(item.get("url") or item.get("landing_page") or ""),
    }


def _extract_list_from_payload(payload: Any) -> List[Dict[str, Any]]:
    """Safely extracts record list from AccessTrade JSON payload."""
    if isinstance(payload, list):
        return [x for x in payload if isinstance(x, dict)]
    if isinstance(payload, dict):
        for key in ("data", "results", "campaigns", "transactions", "offers"):
            val = payload.get(key)
            if isinstance(val, list):
                return [x for x in val if isinstance(x, dict)]
    return []


def _normalize_transaction_record(item: Dict[str, Any]) -> Dict[str, Any]:
    """Maps a single AccessTrade transaction item to standard Dashboard schema."""
    tx_id = str(item.get("id") or item.get("transaction_id") or item.get("order_id") or "")
    product_id = str(item.get("product_id") or item.get("sku") or tx_id or "AT_ITEM")
    product_name = str(
        item.get("product_name")
        or item.get("campaign_name")
        or item.get("campaign")
        or item.get("merchant")
        or "Giao dịch AccessTrade"
    ).strip()
    merchant = str(item.get("merchant") or item.get("campaign") or "AccessTrade").strip()
    category = str(item.get("product_category") or item.get("category") or merchant or "Affiliate").strip()

    def _to_float(v: Any) -> float:
        if v is None or v == "":
            return 0.0
        try:
            return max(0.0, float(v))
        except (ValueError, TypeError):
            return 0.0

    revenue = _to_float(item.get("billing") or item.get("amount") or item.get("revenue") or item.get("product_price"))
    commission = _to_float(item.get("pub_commission") or item.get("commission") or item.get("reward"))
    price = _to_float(item.get("product_price") or revenue)
    orders = max(1, int(_to_float(item.get("quantity") or item.get("orders") or 1)))

    raw_date = (
        item.get("sales_time")
        or item.get("click_time")
        or item.get("confirmed_time")
        or item.get("created_at")
        or item.get("date")
        or datetime.now(timezone.utc).strftime("%Y-%m-%d")
    )
    date_str = str(raw_date)[:10]

    # Map merchant name cleanly to platform if known, else keep AccessTrade (merchant)
    m_lower = merchant.lower()
    if "shopee" in m_lower:
        platform = "Shopee"
    elif "lazada" in m_lower:
        platform = "Lazada"
    elif "tiktok" in m_lower:
        platform = "TikTok Shop"
    else:
        platform = f"AccessTrade ({merchant})" if merchant and merchant.lower() != "accesstrade" else "AccessTrade"

    return {
        "product_id": product_id,
        "product_name": product_name,
        "category": category,
        "price": int(round(price)),
        "clicks": 0,
        "orders": orders,
        "revenue": int(round(revenue)),
        "commission": int(round(commission)),
        "ad_cost": 0,
        "platform": platform,
        "region": "Toàn quốc (AccessTrade)",
        "date": date_str,
    }


class AccessTradeConnector:
    """HTTPS client for AccessTrade Publisher API v1 with fallback cache."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: str = ACCESSTRADE_BASE_URL,
        timeout: int = DEFAULT_TIMEOUT_SECONDS,
    ):
        self.api_key = (api_key if api_key is not None else get_accesstrade_api_key()).strip()
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def _headers(self) -> Dict[str, str]:
        return {
            "Authorization": f"Token {self.api_key}",
            "Accept": "application/json",
            "User-Agent": "FintechAffiliateAI/1.0",
        }

    def _get(self, path: str, params: Optional[Dict[str, Any]] = None) -> Tuple[Optional[requests.Response], float, Optional[str]]:
        """Executes GET request and returns (response, elapsed_ms, error_message)."""
        if not self.api_key:
            return None, 0.0, "Chưa cấu hình ACCESSTRADE_API_KEY trong file .env."

        url = f"{self.base_url}/{path.lstrip('/')}"
        start = time.perf_counter()
        try:
            resp = requests.get(url, headers=self._headers(), params=params, timeout=self.timeout)
            elapsed_ms = round((time.perf_counter() - start) * 1000, 1)
            return resp, elapsed_ms, None
        except requests.Timeout:
            elapsed_ms = round((time.perf_counter() - start) * 1000, 1)
            return None, elapsed_ms, f"Quá thời gian chờ ({self.timeout}s) khi kết nối AccessTrade API."
        except requests.RequestException as exc:
            elapsed_ms = round((time.perf_counter() - start) * 1000, 1)
            return None, elapsed_ms, f"Không thể kết nối AccessTrade API (mất mạng/lỗi HTTPS): {exc.__class__.__name__}"

    def fetch_campaigns(self, limit: int = 100) -> Dict[str, Any]:
        """
        Endpoint 1: Fetches live active campaigns & commission policies.
        Tries GET /v1/campaigns first, falls back to GET /v1/offers_informations if needed,
        and uses in-memory fallback cache on network failure.
        """
        resp, elapsed_ms, err = self._get("campaigns", params={"limit": limit})

        if err is None and resp is not None and resp.status_code == 200:
            try:
                raw_items = _extract_list_from_payload(resp.json())
            except ValueError:
                raw_items = []

            # Fallback to offers_informations if campaigns returned empty
            if not raw_items:
                resp2, ms2, err2 = self._get("offers_informations", params={"limit": limit})
                elapsed_ms = round(elapsed_ms + ms2, 1)
                if err2 is None and resp2 is not None and resp2.status_code == 200:
                    try:
                        raw_items = _extract_list_from_payload(resp2.json())
                    except ValueError:
                        raw_items = []

            campaigns = [_normalize_campaign(item) for item in raw_items]
            _FALLBACK_CACHE["campaigns"] = campaigns
            _FALLBACK_CACHE["last_synced_at"] = datetime.now().isoformat()

            return {
                "connected": True,
                "http_status": 200,
                "response_time_ms": elapsed_ms,
                "count": len(campaigns),
                "from_cache": False,
                "message": f"Lấy thành công {len(campaigns)} chiến dịch thực tế từ AccessTrade (HTTP 200).",
                "data": campaigns,
            }

        http_status = resp.status_code if resp is not None else None
        detail = err or f"AccessTrade API trả về HTTP {http_status}."
        if http_status in (401, 403):
            detail = f"API Key không hợp lệ hoặc chưa được cấp quyền (HTTP {http_status})."

        # Fallback Cache when offline/error
        cached = _FALLBACK_CACHE.get("campaigns", [])
        if cached:
            return {
                "connected": False,
                "http_status": http_status,
                "response_time_ms": elapsed_ms,
                "count": len(cached),
                "from_cache": True,
                "message": f"{detail} Đang hiển thị {len(cached)} chiến dịch từ bộ nhớ đệm (Fallback Cache).",
                "data": cached,
            }

        return {
            "connected": False,
            "http_status": http_status,
            "response_time_ms": elapsed_ms,
            "count": 0,
            "from_cache": False,
            "message": detail,
            "data": [],
        }

    def fetch_transactions(self, days: int = 90) -> Dict[str, Any]:
        """
        Endpoint 2: Fetches live transactions in the last `days` days (ISO 8601 since/until).
        Never crashes when HTTP 200 returns 0 transactions (new Publisher account).
        """
        now_utc = datetime.now(timezone.utc)
        since_dt = now_utc - timedelta(days=max(1, int(days)))
        params = {
            "since": since_dt.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "until": now_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "limit": 200,
        }

        resp, elapsed_ms, err = self._get("transactions", params=params)

        if err is None and resp is not None and resp.status_code == 200:
            try:
                raw_items = _extract_list_from_payload(resp.json())
            except ValueError:
                raw_items = []

            normalized = [_normalize_transaction_record(item) for item in raw_items]
            _FALLBACK_CACHE["transactions"] = normalized
            _FALLBACK_CACHE["last_synced_at"] = datetime.now().isoformat()

            if len(normalized) == 0:
                msg = "Kết nối AccessTrade API thành công (HTTP 200) — Tài khoản mới chưa phát sinh đơn hàng"
            else:
                msg = f"Kết nối AccessTrade API thành công (HTTP 200) — Đã đồng bộ {len(normalized)} giao dịch trong {days} ngày gần nhất."

            return {
                "connected": True,
                "http_status": 200,
                "response_time_ms": elapsed_ms,
                "count": len(normalized),
                "from_cache": False,
                "since": params["since"],
                "until": params["until"],
                "message": msg,
                "data": normalized,
            }

        http_status = resp.status_code if resp is not None else None
        detail = err or f"AccessTrade API trả về HTTP {http_status}."
        if http_status in (401, 403):
            detail = f"API Key không hợp lệ hoặc bị từ chối truy cập (HTTP {http_status})."

        cached = _FALLBACK_CACHE.get("transactions", [])
        if cached:
            return {
                "connected": False,
                "http_status": http_status,
                "response_time_ms": elapsed_ms,
                "count": len(cached),
                "from_cache": True,
                "since": params["since"],
                "until": params["until"],
                "message": f"{detail} Đang sử dụng {len(cached)} giao dịch từ Fallback Cache.",
                "data": cached,
            }

        return {
            "connected": False,
            "http_status": http_status,
            "response_time_ms": elapsed_ms,
            "count": 0,
            "from_cache": False,
            "since": params["since"],
            "until": params["until"],
            "message": detail,
            "data": [],
        }

    def get_live_status(self, days: int = 90) -> Dict[str, Any]:
        """Checks both campaigns and transactions endpoints and returns combined live status."""
        camp_res = self.fetch_campaigns()
        tx_res = self.fetch_transactions(days=days)

        connected = bool(camp_res["connected"] or tx_res["connected"])
        http_status = tx_res["http_status"] or camp_res["http_status"]
        total_ms = round(camp_res["response_time_ms"] + tx_res["response_time_ms"], 1)

        if connected and tx_res["count"] == 0:
            message = "Kết nối AccessTrade API thành công (HTTP 200) — Tài khoản mới chưa phát sinh đơn hàng"
        elif connected:
            message = (
                f"Kết nối AccessTrade API thành công (HTTP 200) — "
                f"{camp_res['count']} chiến dịch, {tx_res['count']} giao dịch thật."
            )
        else:
            message = camp_res["message"] if not camp_res["connected"] else tx_res["message"]

        return {
            "connected": connected,
            "api_key_configured": bool(self.api_key),
            "http_status": http_status,
            "response_time_ms": total_ms,
            "campaigns_count": camp_res["count"],
            "transactions_count": tx_res["count"],
            "from_cache": bool(camp_res["from_cache"] or tx_res["from_cache"]),
            "message": message,
            "checked_at": datetime.now().isoformat(),
            "campaigns": camp_res["data"],
            "transactions": tx_res["data"],
        }


def transactions_to_dataframe(records: List[Dict[str, Any]]) -> pd.DataFrame:
    """Converts normalized AccessTrade transaction records to standard Dashboard DataFrame."""
    if not records:
        return pd.DataFrame(columns=STANDARD_COLUMNS)
    return clean_and_normalize(records)


def clear_fallback_cache() -> None:
    """Clears in-memory fallback cache (primarily for deterministic testing)."""
    _FALLBACK_CACHE["campaigns"] = []
    _FALLBACK_CACHE["transactions"] = []
    _FALLBACK_CACHE["last_synced_at"] = None
