"""
FastAPI Live API Router for AccessTrade Real-Time Integration.
Mounted onto the main FastAPI app in api/mock_api.py.
"""

from fastapi import APIRouter, Query

from services.connectors.accesstrade_connector import AccessTradeConnector

router = APIRouter(prefix="/api/live/accesstrade", tags=["AccessTrade Live API"])


@router.get("/status")
def get_accesstrade_status(days: int = Query(90, ge=1, le=365)):
    """Checks live connection to AccessTrade API and returns HTTP status, latency, and counts."""
    connector = AccessTradeConnector()
    status = connector.get_live_status(days=days)
    return {
        "connected": status["connected"],
        "api_key_configured": status["api_key_configured"],
        "http_status": status["http_status"],
        "response_time_ms": status["response_time_ms"],
        "campaigns_count": status["campaigns_count"],
        "transactions_count": status["transactions_count"],
        "from_cache": status["from_cache"],
        "message": status["message"],
        "checked_at": status["checked_at"],
    }


@router.get("/campaigns")
def get_accesstrade_campaigns(limit: int = Query(100, ge=1, le=500)):
    """Returns live active campaigns & commission policies from AccessTrade."""
    connector = AccessTradeConnector()
    return connector.fetch_campaigns(limit=limit)


@router.get("/transactions")
def get_accesstrade_transactions(days: int = Query(90, ge=1, le=365)):
    """Returns live transactions (last N days) plus live campaigns fallback for new accounts."""
    connector = AccessTradeConnector()
    status = connector.get_live_status(days=days)
    return {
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
