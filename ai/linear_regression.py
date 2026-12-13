"""
Linear Regression Forecasting Module
Implements Scikit-learn LinearRegression for monthly revenue prediction.
Complies with Section 14 of requirements and Section 2.3.2 of CNDVTC.docx.
Evaluates actual MAE and RMSE without fabricated metrics.
"""

from typing import Dict, Any, List, Tuple, Optional
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score


def train_and_forecast_monthly_revenue(month_summary: pd.DataFrame) -> Dict[str, Any]:
    """
    Fits a Linear Regression model on historical monthly revenue data
    and forecasts the revenue for the upcoming month.
    
    Validates minimum data requirements (at least 3 data points).
    Returns forecast value, model metrics (MAE, RMSE, R2), and fitted line points.
    """
    if month_summary is None or len(month_summary) < 3:
        n_months = 0 if month_summary is None else len(month_summary)
        return {
            "success": False,
            "message": (
                f"Không đủ dữ liệu lịch sử để dự báo. "
                f"Cần tối thiểu 3 tháng dữ liệu lịch sử để huấn luyện mô hình Hồi quy tuyến tính (hiện có {n_months} tháng). "
                f"Hãy chuyển sang chế độ Mô phỏng (6 tháng) để xem đầy đủ đồ thị dự báo AI."
            ),
            "forecast_value": None,
            "next_month": None,
            "mae": None,
            "rmse": None,
            "r2": None,
            "history_df": pd.DataFrame()
        }

    df = month_summary.sort_values(by="month").copy().reset_index(drop=True)
    df["time_idx"] = np.arange(len(df))

    # Features: time index, and optional ad_cost if available
    X = df[["time_idx"]].values
    y = df["revenue"].values

    model = LinearRegression()
    model.fit(X, y)

    # In-sample predictions
    y_pred = model.predict(X)
    df["fitted_revenue"] = np.round(y_pred, 0)

    # Calculate actual metrics
    mae = float(mean_absolute_error(y, y_pred))
    rmse = float(np.sqrt(mean_squared_error(y, y_pred)))
    r2 = float(r2_score(y, y_pred)) if len(df) > 1 else 1.0

    # Next month index
    next_idx = np.array([[len(df)]])
    next_rev = float(model.predict(next_idx)[0])
    # Enforce non-negative revenue prediction
    next_rev = max(0.0, next_rev)

    # Calculate next month label
    last_month_str = df.iloc[-1]["month"]
    try:
        y_val, m_val = map(int, last_month_str.split("-"))
        if m_val == 12:
            next_month_str = f"{y_val + 1}-01"
        else:
            next_month_str = f"{y_val}-{m_val + 1:02d}"
    except Exception:
        next_month_str = "Tháng kế tiếp"

    trend_direction = "Tăng trưởng" if model.coef_[0] > 0 else "Giảm sút"
    monthly_change_est = float(model.coef_[0])

    return {
        "success": True,
        "message": "Dự báo tuyến tính thành công (Scikit-learn LinearRegression Prototype).",
        "forecast_value": round(next_rev, 0),
        "next_month": next_month_str,
        "monthly_trend_delta": round(monthly_change_est, 0),
        "trend_direction": trend_direction,
        "mae": round(mae, 0),
        "rmse": round(rmse, 0),
        "r2": round(r2, 4),
        "history_df": df
    }


def evaluate_walk_forward_backtest(month_summary: pd.DataFrame) -> Dict[str, Any]:
    """
    Evaluates 1-step-ahead out-of-sample forecasting accuracy via expanding-window
    Walk-Forward Backtest starting from the 4th month (requires >= 4 monthly points).

    Compares MAE and RMSE across 3 methods:
      1. Linear Regression (expanding window)
      2. Baseline 1 — Naive (previous month: y_hat_t = y_{t-1})
      3. Baseline 2 — Moving Average (3 most recent months)
    """
    n_months = 0 if month_summary is None else len(month_summary)
    if month_summary is None or n_months < 4:
        return {
            "success": False,
            "message": (
                f"Cần tối thiểu 4 tháng dữ liệu để chạy kiểm chứng Walk-Forward Backtest "
                f"(đánh giá dự báo 1 bước từ tháng thứ 4 trở đi; tập dữ liệu đang lọc hiện có {n_months} tháng)."
            ),
            "n_months": n_months,
            "evaluated_steps": 0,
            "evaluated_months": [],
            "models": [],
            "best_by_mae": None,
            "best_by_rmse": None,
            "lr_beats_baselines": False,
            "insight": "",
            "step_details": [],
        }

    df = month_summary.sort_values(by="month").copy().reset_index(drop=True)
    y = df["revenue"].astype(float).values
    months = df["month"].astype(str).tolist()

    actuals: List[float] = []
    lr_preds: List[float] = []
    naive_preds: List[float] = []
    ma3_preds: List[float] = []
    eval_months: List[str] = []
    step_details: List[Dict[str, Any]] = []

    for t in range(3, len(df)):
        X_train = np.arange(t).reshape(-1, 1)
        y_train = y[:t]

        lr_model = LinearRegression()
        lr_model.fit(X_train, y_train)
        pred_lr = max(0.0, float(lr_model.predict(np.array([[t]]))[0]))
        pred_naive = float(y[t - 1])
        pred_ma3 = float(np.mean(y[t - 3 : t]))
        y_true = float(y[t])

        actuals.append(y_true)
        lr_preds.append(pred_lr)
        naive_preds.append(pred_naive)
        ma3_preds.append(pred_ma3)
        eval_months.append(months[t])
        step_details.append({
            "month": months[t],
            "actual": round(y_true, 0),
            "linear_regression": round(pred_lr, 0),
            "naive_baseline": round(pred_naive, 0),
            "moving_average_3": round(pred_ma3, 0),
        })

    def _calc_metrics(preds: List[float]) -> Tuple[float, float]:
        m_mae = float(mean_absolute_error(actuals, preds))
        m_rmse = float(np.sqrt(mean_squared_error(actuals, preds)))
        return round(m_mae, 0), round(m_rmse, 0)

    lr_mae, lr_rmse = _calc_metrics(lr_preds)
    naive_mae, naive_rmse = _calc_metrics(naive_preds)
    ma3_mae, ma3_rmse = _calc_metrics(ma3_preds)

    models = [
        {
            "model_key": "linear_regression",
            "model_name": "Linear Regression (Mô hình hiện tại)",
            "mae": lr_mae,
            "rmse": lr_rmse,
        },
        {
            "model_key": "naive_baseline",
            "model_name": "Baseline 1 — Naive (Giữ nguyên tháng trước)",
            "mae": naive_mae,
            "rmse": naive_rmse,
        },
        {
            "model_key": "moving_average_3",
            "model_name": "Baseline 2 — Trung bình trượt (MA 3 tháng)",
            "mae": ma3_mae,
            "rmse": ma3_rmse,
        },
    ]

    best_mae_item = min(models, key=lambda m: m["mae"])
    best_rmse_item = min(models, key=lambda m: m["rmse"])

    baselines = models[1:]
    best_base_mae_item = min(baselines, key=lambda m: m["mae"])
    best_base_rmse_item = min(baselines, key=lambda m: m["rmse"])

    lr_strictly_better = (
        lr_mae < best_base_mae_item["mae"] * 0.99
        and lr_rmse < best_base_rmse_item["rmse"] * 0.99
    )

    evaluated_steps = len(eval_months)
    if lr_strictly_better:
        insight = (
            f"Nhận xét khách quan (trên tập dữ liệu đang lọc gồm {len(df)} tháng, kiểm chứng {evaluated_steps} bước ngoại mẫu): "
            f"Linear Regression đạt MAE ({int(lr_mae):,} ₫) và RMSE ({int(lr_rmse):,} ₫) thấp hơn cả hai Baseline "
            f"(Naive và Trung bình trượt 3 tháng). Tuy nhiên do chuỗi thời gian còn ngắn ({len(df)} tháng), "
            f"kết quả chỉ mang tính tham khảo ngắn hạn và cần theo dõi thêm trên chuỗi dài hơn hoặc mở rộng sang mô hình chuỗi thời gian/DNN."
        )
    else:
        insight = (
            f"Nhận xét khách quan (trên tập dữ liệu đang lọc gồm {len(df)} tháng, kiểm chứng {evaluated_steps} bước ngoại mẫu): "
            f"Linear Regression (MAE: {int(lr_mae):,} ₫ · RMSE: {int(lr_rmse):,} ₫) có sai số tương đương hoặc cao hơn "
            f"mô hình đối chứng {best_base_mae_item['model_name']} (MAE: {int(best_base_mae_item['mae']):,} ₫ · "
            f"RMSE: {int(best_base_mae_item['rmse']):,} ₫). Điều này phản ánh trung thực hạn chế của hồi quy tuyến tính đơn biến "
            f"trên chuỗi dữ liệu ngắn có biến động chiến dịch/mùa vụ — là cơ sở thực nghiệm để mở rộng sang mô hình chuỗi thời gian "
            f"chuyên sâu (ARIMA/Prophet) hoặc mạng nơ-ron đa biến (DNN) khi tích lũy đủ dữ liệu dài hạn."
        )

    return {
        "success": True,
        "message": "Kiểm chứng Walk-Forward Backtest hoàn tất.",
        "n_months": len(df),
        "evaluated_steps": evaluated_steps,
        "evaluated_months": eval_months,
        "models": models,
        "best_by_mae": best_mae_item["model_key"],
        "best_by_rmse": best_rmse_item["model_key"],
        "lr_beats_baselines": bool(lr_strictly_better),
        "insight": insight,
        "step_details": step_details,
    }
