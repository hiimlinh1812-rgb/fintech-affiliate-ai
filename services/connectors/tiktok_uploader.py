"""
Smart Data Uploader & Schema Mapper for TikTok Shop Affiliate Excel/CSV Exports.
Handles TikTok Shop's 48-column Vietnamese export format, including dot-separated
thousands currency strings (e.g. '128.999' -> 128999.0 VNĐ), settlement status
filtering, refunded item tracking, and optional ad cost allocation.
"""

import io
import re
from typing import Dict, Any, List, Optional, Tuple, Union

import numpy as np
import pandas as pd

from services.data_cleaner import STANDARD_COLUMNS

TIKTOK_EXTRA_COLUMNS = ["refunded_items", "settlement_status"]
TIKTOK_OUTPUT_COLUMNS = STANDARD_COLUMNS + TIKTOK_EXTRA_COLUMNS

# Column name candidates (trimmed, matched case-insensitively with exact priority)
_COL_ALIASES: Dict[str, List[str]] = {
    "order_id": ["ID đơn hàng", "ID đơn đặt hàng", "Mã đơn hàng", "Order ID"],
    "product_id": ["ID sản phẩm", "Mã sản phẩm", "Product ID", "product_id"],
    "product_name": ["Tên sản phẩm", "Product Name", "product_name"],
    "price": ["Giá", "Giá bán", "Price", "price"],
    "revenue": ["GMV", "Doanh thu", "Tổng GMV", "revenue"],
    "final_commission": [
        "Tổng số tiền nhận được cuối cùng",
        "Tổng số tiền hoa hồng nhận được cuối cùng",
        "Số tiền nhận được cuối cùng",
    ],
    "standard_commission": [
        "Hoa hồng tiêu chuẩn",
        "Hoa hồng ước tính",
        "Hoa hồng",
        "commission",
    ],
    "orders": ["Số món bán ra", "Số lượng bán ra", "Số lượng", "orders"],
    "refunded_items": ["Số món đã hoàn tiền", "Số lượng hoàn tiền", "refunded_items"],
    "settlement_status": [
        "Trạng thái quyết toán đơn hàng",
        "Trạng thái đơn hàng",
        "settlement_status",
    ],
    "order_date": [
        "Ngày đặt hàng",
        "Thời gian đặt hàng",
        "Ngày tạo đơn",
        "date",
    ],
    "settlement_date": [
        "Thời gian quyết toán",
        "Ngày quyết toán",
        "Ngày thanh toán",
    ],
    "shop_name": ["Tên cửa hàng", "Cửa hàng", "Shop"],
    "content_type": ["Loại nội dung", "Nguồn lưu lượng", "Ngành hàng", "category"],
}


def parse_tiktok_vnd(value: Any) -> float:
    """
    Parses Vietnamese currency strings exported by TikTok Shop where '.' is the
    thousands separator (e.g., '128.999' -> 128999.0, '12.900' -> 12900.0).
    Never misinterprets '128.999' as a decimal smaller by 1,000x.
    """
    if value is None:
        return 0.0
    if isinstance(value, (int, np.integer)):
        return float(value)
    if isinstance(value, (float, np.floating)):
        if np.isnan(value):
            return 0.0
        return float(value)

    text = str(value).strip()
    if not text or text.lower() in {"nan", "none", "null", "-", "--", "n/a"}:
        return 0.0

    # Strip currency symbols/labels and whitespace
    cleaned = re.sub(r"(?i)(vnđ|vnd|đ|₫|\s+)", "", text)
    if not cleaned or cleaned in {"-", "--"}:
        return 0.0

    # Handle negative sign cleanly
    negative = cleaned.startswith("-")
    unsigned = cleaned.lstrip("+-")
    if not unsigned:
        return 0.0

    # Case 1: Vietnamese thousands grouping with dots: e.g. '128.999', '12.900', '1.250.000'
    if re.fullmatch(r"\d{1,3}(?:\.\d{3})+", unsigned):
        val = float(unsigned.replace(".", ""))
    # Case 2: Comma thousands grouping: e.g. '128,999', '1,250,000'
    elif re.fullmatch(r"\d{1,3}(?:,\d{3})+", unsigned):
        val = float(unsigned.replace(",", ""))
    # Case 3: Pure integer string: e.g. '128999'
    elif re.fullmatch(r"\d+", unsigned):
        val = float(unsigned)
    # Case 4: Standard decimal ending in .0 / .00 (from numeric serialization like '128999.0')
    elif re.fullmatch(r"\d+\.0{1,2}", unsigned):
        val = float(unsigned)
    # Case 5: Vietnamese format with trailing ',00' decimals: e.g. '1.250.000,00'
    elif re.fullmatch(r"\d{1,3}(?:\.\d{3})+,0{1,2}", unsigned):
        val = float(unsigned.split(",")[0].replace(".", ""))
    else:
        # Fallback: remove '.' and ',' thousands separators per TikTok VND convention
        digits_only = unsigned.replace(".", "").replace(",", "")
        try:
            val = float(digits_only)
        except ValueError:
            return 0.0

    return -val if negative else val


def _parse_int(value: Any) -> int:
    """Safely parses count fields (orders, refunded_items) as non-negative integer."""
    num = parse_tiktok_vnd(value)
    return max(0, int(round(num)))


def _find_column(df_columns: List[str], candidates: List[str]) -> Optional[str]:
    """Finds the best matching column name from a DataFrame header list."""
    exact_map = {str(c).strip(): c for c in df_columns}
    lower_map = {str(c).strip().lower(): c for c in df_columns}

    for cand in candidates:
        if cand in exact_map:
            return exact_map[cand]
    for cand in candidates:
        if cand.lower() in lower_map:
            return lower_map[cand.lower()]
    return None


def _parse_tiktok_dates(series: pd.Series) -> pd.Series:
    """Parses TikTok Shop date strings ('%d/%m/%Y %H:%M:%S' with safe fallbacks)."""
    cleaned = series.fillna("").astype(str).str.strip()
    parsed = pd.to_datetime(cleaned, format="%d/%m/%Y %H:%M:%S", errors="coerce")

    missing_mask = parsed.isna() & (cleaned != "")
    if missing_mask.any():
        parsed_short = pd.to_datetime(cleaned[missing_mask], format="%d/%m/%Y", errors="coerce")
        parsed = parsed.fillna(parsed_short)

    missing_mask = parsed.isna() & (cleaned != "")
    if missing_mask.any():
        parsed_iso = pd.to_datetime(cleaned[missing_mask], format="%Y-%m-%d %H:%M:%S", errors="coerce")
        parsed = parsed.fillna(parsed_iso)

    missing_mask = parsed.isna() & (cleaned != "")
    if missing_mask.any():
        parsed_flex = pd.to_datetime(cleaned[missing_mask], dayfirst=True, errors="coerce")
        parsed = parsed.fillna(parsed_flex)

    return parsed


def _read_raw_table(file_source: Union[str, bytes, io.BytesIO, Any], filename: Optional[str] = None) -> pd.DataFrame:
    """Reads .xlsx or .csv strictly with dtype=str so TikTok currency strings are never mangled."""
    inferred_name = filename or getattr(file_source, "name", "") or (file_source if isinstance(file_source, str) else "")
    lower_name = str(inferred_name).lower()

    if isinstance(file_source, bytes):
        raw_bytes = file_source
    elif isinstance(file_source, str):
        with open(file_source, "rb") as f:
            raw_bytes = f.read()
    elif hasattr(file_source, "getvalue"):
        raw_bytes = file_source.getvalue()
    elif hasattr(file_source, "read"):
        if hasattr(file_source, "seek"):
            file_source.seek(0)
        raw_bytes = file_source.read()
    else:
        raise ValueError("Định dạng nguồn tệp không hợp lệ.")

    if lower_name.endswith(".csv"):
        for encoding in ("utf-8-sig", "utf-8", "cp1258", "latin1"):
            try:
                return pd.read_csv(io.BytesIO(raw_bytes), dtype=str, encoding=encoding)
            except UnicodeDecodeError:
                continue
        raise ValueError("Không thể giải mã tệp CSV (hãy lưu dưới dạng UTF-8).")

    # Default Excel (.xlsx / .xls)
    return pd.read_excel(io.BytesIO(raw_bytes), dtype=str, engine="openpyxl")


def apply_additional_ad_cost(df: pd.DataFrame, extra_ad_cost: float = 0.0) -> pd.DataFrame:
    """
    Allocates optional user-entered ad cost (VNĐ) across rows proportionally to commission
    (or evenly if total commission is 0) so Profit and ROI stay consistent across all views.
    """
    if df is None or df.empty:
        return df

    out = df.copy()
    total_ads = max(0, int(round(float(extra_ad_cost or 0.0))))

    if total_ads == 0:
        out["ad_cost"] = 0
    else:
        total_comm = float(out["commission"].sum())
        if total_comm > 0:
            weights = out["commission"].astype(float) / total_comm
        else:
            weights = pd.Series(1.0 / len(out), index=out.index)

        allocated = np.floor(weights * total_ads).astype(int)
        remainder = int(total_ads - int(allocated.sum()))
        if remainder > 0:
            top_idx = weights.idxmax()
            allocated.loc[top_idx] += remainder
        out["ad_cost"] = allocated

    out["profit"] = out["commission"] - out["ad_cost"]
    out["roi"] = np.where(
        out["ad_cost"] > 0,
        np.round(out["commission"] / out["ad_cost"], 2),
        0.0,
    )
    return out


def parse_tiktok_affiliate_file(
    file_source: Union[str, bytes, io.BytesIO, Any],
    filename: Optional[str] = None,
    only_settled: bool = True,
    extra_ad_cost: float = 0.0,
) -> Dict[str, Any]:
    """
    Reads and normalizes a TikTok Shop Affiliate Excel/CSV export into Dashboard schema.
    Returns:
      {
        "df": active DataFrame (settled orders by default),
        "all_orders_df": all parsed order rows,
        "summary": {
            "total_rows", "settled_count", "refunded_orders_count",
            "refunded_items_total", "pending_or_other_count",
            "total_gmv", "total_commission", "avg_settlement_days",
            "months", "only_settled_applied", "source_filename"
        }
      }
    """
    raw_df = _read_raw_table(file_source, filename=filename)
    if raw_df is None or raw_df.empty:
        empty = pd.DataFrame(columns=TIKTOK_OUTPUT_COLUMNS)
        return {
            "df": empty,
            "all_orders_df": empty,
            "summary": {
                "total_rows": 0,
                "settled_count": 0,
                "refunded_orders_count": 0,
                "refunded_items_total": 0,
                "pending_or_other_count": 0,
                "total_gmv": 0,
                "total_commission": 0,
                "avg_settlement_days": None,
                "months": [],
                "only_settled_applied": only_settled,
                "source_filename": filename or getattr(file_source, "name", "uploaded_file"),
            },
        }

    # Normalize column headers by stripping whitespace
    raw_df = raw_df.rename(columns={c: str(c).strip() for c in raw_df.columns})
    cols = list(raw_df.columns)

    c_prod_id = _find_column(cols, _COL_ALIASES["product_id"])
    c_prod_name = _find_column(cols, _COL_ALIASES["product_name"])
    c_price = _find_column(cols, _COL_ALIASES["price"])
    c_gmv = _find_column(cols, _COL_ALIASES["revenue"])
    c_final_comm = _find_column(cols, _COL_ALIASES["final_commission"])
    c_std_comm = _find_column(cols, _COL_ALIASES["standard_commission"])
    c_orders = _find_column(cols, _COL_ALIASES["orders"])
    c_refunded = _find_column(cols, _COL_ALIASES["refunded_items"])
    c_status = _find_column(cols, _COL_ALIASES["settlement_status"])
    c_order_date = _find_column(cols, _COL_ALIASES["order_date"])
    c_settle_date = _find_column(cols, _COL_ALIASES["settlement_date"])
    c_shop = _find_column(cols, _COL_ALIASES["shop_name"])
    c_content = _find_column(cols, _COL_ALIASES["content_type"])

    if not any([c_gmv, c_final_comm, c_std_comm, c_prod_name]):
        raise ValueError(
            "Không nhận diện được cột dữ liệu TikTok Shop (cần ít nhất các cột như "
            "'Tên sản phẩm', 'GMV', 'Hoa hồng tiêu chuẩn' hoặc 'Tổng số tiền nhận được cuối cùng')."
        )

    n = len(raw_df)
    out = pd.DataFrame(index=raw_df.index)

    out["product_id"] = (
        raw_df[c_prod_id].fillna("").astype(str).str.strip()
        if c_prod_id
        else [f"TT_{i:04d}" for i in range(n)]
    )
    out["product_name"] = (
        raw_df[c_prod_name].fillna("Sản phẩm TikTok Shop").astype(str).str.strip().str.replace(r"\s+", " ", regex=True)
        if c_prod_name
        else "Sản phẩm TikTok Shop"
    )

    # Category: Tên cửa hàng -> Loại nội dung -> fallback
    if c_shop and c_content:
        shop_vals = raw_df[c_shop].fillna("").astype(str).str.strip()
        content_vals = raw_df[c_content].fillna("").astype(str).str.strip()
        out["category"] = np.where(shop_vals != "", shop_vals, np.where(content_vals != "", content_vals, "TikTok Shop"))
    elif c_shop:
        out["category"] = raw_df[c_shop].fillna("TikTok Shop").astype(str).str.strip().replace("", "TikTok Shop")
    elif c_content:
        out["category"] = raw_df[c_content].fillna("TikTok Shop").astype(str).str.strip().replace("", "TikTok Shop")
    else:
        out["category"] = "TikTok Shop"

    # Numeric VND parsing (handling dot-thousands strings strictly)
    out["price"] = raw_df[c_price].apply(parse_tiktok_vnd).clip(lower=0).round().astype(int) if c_price else 0
    out["revenue"] = raw_df[c_gmv].apply(parse_tiktok_vnd).clip(lower=0).round().astype(int) if c_gmv else 0

    # Commission: prioritize 'Tổng số tiền nhận được cuối cùng' when present and non-blank; fallback to 'Hoa hồng tiêu chuẩn'
    def _resolve_commission(row_idx: Any) -> float:
        if c_final_comm:
            raw_final = raw_df.at[row_idx, c_final_comm]
            s_final = "" if raw_final is None or pd.isna(raw_final) else str(raw_final).strip()
            if s_final and s_final.lower() not in {"nan", "none", "-", "--", "n/a"}:
                return max(0.0, parse_tiktok_vnd(raw_final))
        if c_std_comm:
            return max(0.0, parse_tiktok_vnd(raw_df.at[row_idx, c_std_comm]))
        return 0.0

    out["commission"] = [int(round(_resolve_commission(idx))) for idx in raw_df.index]

    out["orders"] = raw_df[c_orders].apply(_parse_int) if c_orders else 1
    out["refunded_items"] = raw_df[c_refunded].apply(_parse_int) if c_refunded else 0
    out["settlement_status"] = (
        raw_df[c_status].fillna("Chưa xác định").astype(str).str.strip()
        if c_status
        else "Đã quyết toán"
    )

    # Dates & months
    if c_order_date:
        order_dt = _parse_tiktok_dates(raw_df[c_order_date])
    else:
        order_dt = pd.Series([pd.Timestamp.now()] * n, index=raw_df.index)

    fallback_dt = pd.Timestamp.now()
    valid_order_dt = order_dt.copy()
    out["date"] = order_dt.apply(lambda d: d.strftime("%Y-%m-%d") if pd.notna(d) else fallback_dt.strftime("%Y-%m-%d"))
    out["month"] = order_dt.apply(lambda d: d.strftime("%Y-%m") if pd.notna(d) else fallback_dt.strftime("%Y-%m"))

    # Average settlement lead time (days) if settlement date column is available
    avg_settlement_days: Optional[float] = None
    if c_settle_date and c_order_date:
        settle_dt = _parse_tiktok_dates(raw_df[c_settle_date])
        delta_days = (settle_dt - valid_order_dt).dt.total_seconds() / 86400.0
        delta_days = delta_days[(delta_days.notna()) & (delta_days >= 0)]
        if not delta_days.empty:
            avg_settlement_days = round(float(delta_days.mean()), 1)

    # Platform defaults (TikTok Shop export does not include clicks or ad_cost)
    out["clicks"] = 0
    out["conversion_rate"] = 0.0
    out["ad_cost"] = 0
    out["profit"] = out["commission"]
    out["roi"] = 0.0
    out["platform"] = "TikTok Shop"
    out["region"] = "Toàn quốc (TikTok Shop)"

    all_orders_df = out[TIKTOK_OUTPUT_COLUMNS].reset_index(drop=True)

    # Compute settlement/refund statistics across ALL uploaded rows
    status_lower = all_orders_df["settlement_status"].str.lower()
    settled_mask = status_lower.str.contains("đã quyết toán|settled|hoàn tất", regex=True, na=False)
    refunded_mask = (all_orders_df["refunded_items"] > 0) | status_lower.str.contains("hoàn tiền|hủy|không đủ điều kiện|refund|cancel", regex=True, na=False)

    settled_count = int(settled_mask.sum())
    refunded_orders_count = int(refunded_mask.sum())
    refunded_items_total = int(all_orders_df["refunded_items"].sum())
    pending_or_other_count = int((~settled_mask & ~refunded_mask).sum())

    if only_settled and c_status and settled_count > 0:
        active_df = all_orders_df[settled_mask].reset_index(drop=True)
        only_settled_applied = True
    else:
        active_df = all_orders_df.copy()
        only_settled_applied = False

    # Apply optional user-entered ad cost
    active_df = apply_additional_ad_cost(active_df, extra_ad_cost=extra_ad_cost)

    months = sorted(active_df["month"].dropna().unique().tolist())

    summary = {
        "total_rows": int(len(all_orders_df)),
        "active_rows": int(len(active_df)),
        "settled_count": settled_count,
        "refunded_orders_count": refunded_orders_count,
        "refunded_items_total": refunded_items_total,
        "pending_or_other_count": pending_or_other_count,
        "total_gmv": int(active_df["revenue"].sum()) if not active_df.empty else 0,
        "total_commission": int(active_df["commission"].sum()) if not active_df.empty else 0,
        "avg_settlement_days": avg_settlement_days,
        "months": months,
        "only_settled_applied": only_settled_applied,
        "source_filename": filename or getattr(file_source, "name", "uploaded_file"),
    }

    return {
        "df": active_df,
        "all_orders_df": all_orders_df,
        "summary": summary,
    }
