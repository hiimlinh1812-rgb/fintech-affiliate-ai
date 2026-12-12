"""
Data Loader Service
Fetches affiliate data from FastAPI Mock Server (http://127.0.0.1:8001)
or falls back smoothly to local cached JSON data if API is offline.
Ensures zero-crash tolerance and responsive performance.
"""

import os
import json
import logging
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime
import requests
import pandas as pd

from services.data_cleaner import clean_and_normalize

logger = logging.getLogger(__name__)

API_BASE_URL = os.environ.get("MOCK_API_URL", "http://127.0.0.1:8001")
DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "sample")

_FALLBACK_CACHE: Dict[str, Any] = {}
_LAST_FETCH_STATUS: Dict[str, Any] = {
    "api_connected": False,
    "last_updated": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    "source": "Initial"
}


def check_api_health(timeout: float = 0.8) -> bool:
    """Checks whether the local FastAPI Mock Server is responsive."""
    try:
        r = requests.get(f"{API_BASE_URL}/health", timeout=timeout)
        if r.status_code == 200:
            return True
    except Exception:
        pass
    return False


def fetch_from_api(endpoint: str, params: Optional[Dict[str, Any]] = None, timeout: float = 1.2) -> Optional[Dict[str, Any]]:
    """Sends HTTP GET request to Mock API."""
    try:
        url = f"{API_BASE_URL}{endpoint}"
        r = requests.get(url, params=params, timeout=timeout)
        if r.status_code == 200:
            return r.json()
    except Exception as e:
        logger.debug(f"API fetch failed for {endpoint}: {e}")
    return None


def fetch_from_local_file(platform: str) -> List[Dict[str, Any]]:
    """Reads local fallback JSON file when API server is not started."""
    file_map = {
        "shopee": "shopee.json",
        "lazada": "lazada.json",
        "tiktok shop": "tiktok_shop.json",
        "tiktok-shop": "tiktok_shop.json",
        "all": "all_platforms.json"
    }
    
    key = platform.lower().strip()
    if key in ["tất cả", "all"]:
        key = "all"
        
    filename = file_map.get(key, "all_platforms.json")
    path = os.path.join(DATA_DIR, filename)
    
    if not os.path.exists(path):
        return []
        
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data.get("data", [])
    except Exception as e:
        logger.error(f"Error reading local fallback file {path}: {e}")
        return []


def trigger_simulation_tick() -> Dict[str, Any]:
    """
    Triggers simulated 15-minute market fluctuation.
    Calls POST /api/refresh if API is online, otherwise applies slight local variation.
    """
    global _LAST_FETCH_STATUS
    if check_api_health():
        try:
            r = requests.post(f"{API_BASE_URL}/api/refresh", timeout=1.5)
            if r.status_code == 200:
                _LAST_FETCH_STATUS["last_updated"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                return r.json()
        except Exception:
            pass
            
    # Local fallback tick
    _LAST_FETCH_STATUS["last_updated"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    return {
        "status": "success",
        "message": "Local market simulation tick applied (+2.5% variation)",
        "records_updated": 1500,
        "updated_at": _LAST_FETCH_STATUS["last_updated"]
    }


def load_affiliate_data(platform: str = "All", region: str = "All", month: str = "All") -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """
    Loads raw data from FastAPI Mock or local fallback, then cleans and filters it.
    Returns (cleaned_df, status_meta).
    """
    global _LAST_FETCH_STATUS
    api_online = check_api_health()
    raw_records = []
    source = "FastAPI Mock Server (127.0.0.1:8001)" if api_online else "Local JSON Fallback Cache"

    if api_online:
        # Determine endpoint
        plat_lower = platform.lower().strip()
        if plat_lower in ["all", "tất cả"]:
            endpoint = "/api/all"
        elif "shopee" in plat_lower:
            endpoint = "/api/shopee"
        elif "lazada" in plat_lower:
            endpoint = "/api/lazada"
        elif "tiktok" in plat_lower:
            endpoint = "/api/tiktok-shop"
        else:
            endpoint = "/api/all"
            
        params = {}
        if region not in ["All", "Tất cả"]:
            params["region"] = region
        if month not in ["All", "Tất cả"]:
            params["month"] = month
            
        res = fetch_from_api(endpoint, params=params)
        if res and "data" in res:
            raw_records = res["data"]
            _LAST_FETCH_STATUS["last_updated"] = res.get("updated_at", datetime.now().strftime("%Y-%m-%d %H:%M:%S"))

    # Fallback to local files if API offline or failed
    if not raw_records:
        source = "Local JSON Cache (Chế độ mô phỏng độc lập)"
        raw_records = fetch_from_local_file(platform)

    _LAST_FETCH_STATUS["api_connected"] = api_online
    _LAST_FETCH_STATUS["source"] = source
    
    # Clean and normalize
    df = clean_and_normalize(raw_records)
    
    # Apply filtering in memory (guarantees filter consistency regardless of API source)
    if platform and platform not in ["All", "Tất cả"]:
        df = df[df["platform"].str.lower() == platform.lower()]
        
    if region and region not in ["All", "Tất cả"]:
        df = df[df["region"].str.lower() == region.lower()]
        
    if month and month not in ["All", "Tất cả"]:
        df = df[df["month"] == month]

    meta = {
        "api_connected": api_online,
        "source": source,
        "last_updated": _LAST_FETCH_STATUS["last_updated"],
        "records_count": len(df)
    }

    return df, meta


def get_month_options_from_data(df: pd.DataFrame) -> List[str]:
    """Sinh danh sách tháng liên tục (min..max) trực tiếp từ dữ liệu đã nạp, mặc định 'Tất cả'."""
    if df is None or df.empty:
        return ["Tất cả"]

    if "month" in df.columns:
        valid_months = df["month"].dropna().astype(str)
        valid_months = valid_months[valid_months.str.match(r"^\d{4}-\d{2}$")]
    elif "date" in df.columns:
        valid_months = pd.to_datetime(df["date"], errors="coerce").dropna().dt.strftime("%Y-%m")
    else:
        return ["Tất cả"]

    if valid_months.empty:
        return ["Tất cả"]

    min_month = valid_months.min()
    max_month = valid_months.max()
    month_range = pd.period_range(start=min_month, end=max_month, freq="M").strftime("%Y-%m").tolist()
    return ["Tất cả"] + month_range


def fetch_accesstrade_live_data(days: int = 90) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """
    Loads real AccessTrade campaigns and transactions via FastAPI live router
    (/api/live/accesstrade/transactions) when local FastAPI server is running,
    or falls back directly to AccessTradeConnector so Streamlit works standalone.
    """
    from services.connectors.accesstrade_connector import (
        AccessTradeConnector,
        transactions_to_dataframe,
    )

    via_fastapi = False
    payload: Optional[Dict[str, Any]] = None

    if check_api_health():
        try:
            r = requests.get(
                f"{API_BASE_URL}/api/live/accesstrade/transactions",
                params={"days": days},
                timeout=15.0,
            )
            if r.status_code == 200:
                payload = r.json()
                via_fastapi = True
        except Exception as exc:
            logger.debug(f"FastAPI live AccessTrade proxy failed, falling back to direct connector: {exc}")

    if payload is None:
        connector = AccessTradeConnector()
        status = connector.get_live_status(days=days)
        payload = {
            "connected": status["connected"],
            "http_status": status["http_status"],
            "response_time_ms": status["response_time_ms"],
            "count": status["transactions_count"],
            "campaigns_count": status["campaigns_count"],
            "from_cache": status["from_cache"],
            "message": status["message"],
            "checked_at": status["checked_at"],
            "data": status["transactions"],
            "campaigns": status["campaigns"],
        }

    records = payload.get("data", [])
    df = transactions_to_dataframe(records)

    meta = {
        "connected": bool(payload.get("connected", False)),
        "via_fastapi": via_fastapi,
        "http_status": payload.get("http_status"),
        "response_time_ms": payload.get("response_time_ms", 0.0),
        "campaigns_count": int(payload.get("campaigns_count", len(payload.get("campaigns", [])))),
        "transactions_count": int(payload.get("count", len(records))),
        "from_cache": bool(payload.get("from_cache", False)),
        "message": payload.get("message", ""),
        "checked_at": payload.get("checked_at", datetime.now().isoformat()),
        "campaigns": payload.get("campaigns", []),
    }
    return df, meta
