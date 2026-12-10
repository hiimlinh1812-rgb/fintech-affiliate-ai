"""
Centralized Tax Configuration & Simulation Helpers.

Nguồn pháp lý tham chiếu:
- Luật Thuế Thu nhập cá nhân số 109/2025/QH15 (điểm đ khoản 3 Điều 7)
- Luật Thương mại điện tử số 122/2025/QH15
- Nghị định 68/2026/NĐ-CP và Nghị định 141/2026/NĐ-CP (áp dụng từ 01/01/2026)
- Công văn 7403/CT-TMĐT (ngày 06/10/2026)

Lưu ý: Công cụ mô phỏng, không thay thế tư vấn thuế.
"""

from typing import Dict, Any, Optional

# Tỷ lệ tạm khấu trừ tại nguồn (tách riêng TNCN và GTGT, không gộp thành 10% TNCN)
PIT_WITHHOLDING_RATE: float = 0.05  # 5% thuế TNCN (điểm đ khoản 3 Điều 7 Luật 109/2025/QH15, CV 7403/CT-TMĐT)
VAT_WITHHOLDING_RATE: float = 0.05  # 5% thuế GTGT (phần sàn tạm khấu trừ thực tế trên thị trường)

# Ngưỡng cảnh báo theo năm dương lịch — BẮT BUỘC so sánh trên Tổng Hoa Hồng (commission), không tính trên GMV (revenue)
ANNUAL_COMMISSION_THRESHOLD: int = 1_000_000_000  # 1.000.000.000 VNĐ/năm (1 tỷ đồng/năm)
THRESHOLD_BASIS: str = "commission"
THRESHOLD_PERIOD: str = "năm dương lịch"

# Chỉ hiển thị ước tính quy đổi 12 tháng mang tính tham khảo khi kỳ dữ liệu có từ 3 tháng trở lên
ANNUALIZATION_MIN_MONTHS: int = 3

SIMULATION_DISCLAIMER: str = (
    "Công cụ mô phỏng, không thay thế tư vấn thuế. "
    "Các số liệu khấu trừ và ngưỡng cảnh báo chỉ mang tính tham khảo học thuật, "
    "không thay thế tờ khai hay quyết toán chính thức với cơ quan thuế."
)

LEGAL_SOURCES: Dict[str, str] = {
    "pit_law": "Luật Thuế TNCN số 109/2025/QH15 (điểm đ khoản 3 Điều 7)",
    "ecommerce_law": "Luật Thương mại điện tử số 122/2025/QH15",
    "decree_68": "Nghị định 68/2026/NĐ-CP",
    "decree_141": "Nghị định 141/2026/NĐ-CP (sửa đổi NĐ 68/2026/NĐ-CP, áp dụng từ 01/01/2026)",
    "official_letter": "Công văn 7403/CT-TMĐT (06/10/2026)",
}


def compute_tax_simulation(total_commission: float, months_count: int = 0) -> Dict[str, Any]:
    """
    Tính toán mô phỏng tạm khấu trừ TNCN 5%, GTGT 5%, hoa hồng thực nhận
    và trạng thái so sánh ngưỡng 1 tỷ đồng/năm trên Tổng Hoa Hồng (commission).
    """
    commission = max(0.0, float(total_commission or 0.0))
    months = max(0, int(months_count or 0))

    pit_withheld = int(round(commission * PIT_WITHHOLDING_RATE))
    vat_withheld = int(round(commission * VAT_WITHHOLDING_RATE))
    total_withheld = pit_withheld + vat_withheld
    net_commission = int(round(commission)) - total_withheld

    exceeds_threshold = commission > ANNUAL_COMMISSION_THRESHOLD

    annualized_estimate: Optional[int] = None
    early_warning: bool = False
    if months >= ANNUALIZATION_MIN_MONTHS:
        annualized_estimate = int(round((commission / months) * 12))
        if (not exceeds_threshold) and (months < 12) and (annualized_estimate > ANNUAL_COMMISSION_THRESHOLD):
            early_warning = True

    return {
        "total_commission": int(round(commission)),
        "months_count": months,
        "pit_rate": PIT_WITHHOLDING_RATE,
        "vat_rate": VAT_WITHHOLDING_RATE,
        "pit_withheld": pit_withheld,
        "vat_withheld": vat_withheld,
        "total_withheld": total_withheld,
        "net_commission": net_commission,
        "threshold": ANNUAL_COMMISSION_THRESHOLD,
        "exceeds_threshold": exceeds_threshold,
        "annualized_estimate": annualized_estimate,
        "early_warning": early_warning,
    }
