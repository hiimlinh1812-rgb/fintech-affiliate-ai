# CHANGELOG — Bước 1: Sửa Các Điểm Không Nhất Quán

Ngày thực hiện: 2026-12-09

## 1. Danh Sách File Đã Tạo Mới / Chỉnh Sửa & Lý Do

### 1.1. Module Thuế & Tài Liệu Liên Quan
- **`config/__init__.py`** *(tạo mới)* & **`config/tax_config.py`** *(tạo mới)*:
  - Tập trung hóa toàn bộ hằng số và logic mô phỏng thuế vào một nguồn duy nhất:
    - `PIT_WITHHOLDING_RATE = 0.05` (Tạm khấu trừ TNCN 5%)
    - `VAT_WITHHOLDING_RATE = 0.05` (Tạm khấu trừ GTGT 5% — tách riêng, không gộp thành 10% TNCN)
    - `ANNUAL_COMMISSION_THRESHOLD = 1_000_000_000` (ngưỡng 1.000.000.000 VNĐ/năm dương lịch, bắt buộc so sánh trên Tổng Hoa Hồng `commission`, không tính trên GMV `revenue`)
    - `ANNUALIZATION_MIN_MONTHS = 3` (chỉ tính dòng ước tính tham khảo quy đổi 12 tháng khi dữ liệu ≥ 3 tháng)
  - Ghi đầy đủ nguồn pháp lý: Luật Thuế TNCN số 109/2025/QH15 (điểm đ khoản 3 Điều 7), Luật Thương mại điện tử số 122/2025/QH15, Nghị định 68/2026/NĐ-CP, Nghị định 141/2026/NĐ-CP (áp dụng từ 01/01/2026), Công văn 7403/CT-TMĐT (06/10/2026).
  - Định nghĩa `SIMULATION_DISCLAIMER = "Công cụ mô phỏng, không thay thế tư vấn thuế..."`.
- **`dashboard/legal_tax_page.py`** *(chỉnh sửa)*:
  - Import toàn bộ tỷ lệ, ngưỡng, nguồn pháp lý và hàm `compute_tax_simulation()` từ `config/tax_config.py`, bỏ hoàn toàn giá trị hardcode cũ (`10%`, mốc `2 triệu`, ngưỡng `100 triệu`).
  - Hiển thị cảnh báo rõ trên giao diện: `"Công cụ mô phỏng, không thay thế tư vấn thuế"`.
  - Hiển thị tách riêng **Tạm khấu trừ TNCN 5%** và **Tạm khấu trừ GTGT 5%**, **Hoa Hồng Thực Nhận** (sau trừ cả 2 khoản khấu trừ), kèm ghi chú bù trừ/hoàn thuế khi tổng hoa hồng cả năm ≤ 1 tỷ đồng.
  - So sánh trực tiếp Tổng Hoa Hồng lũy kế của kỳ đang lọc với ngưỡng 1 tỷ đồng/năm kèm nhãn phạm vi kỳ lọc (ví dụ: *"Kỳ đang lọc: 6 tháng"*).
  - Hiển thị dòng **ước tính tham khảo quy đổi 12 tháng** chỉ khi dữ liệu ≥ 3 tháng; nếu lũy kế chưa vượt 1 tỷ nhưng quy đổi 12 tháng vượt 1 tỷ thì chỉ hiện lưu ý cảnh báo sớm nhẹ, không kích hoạt cảnh báo đã vượt ngưỡng.
- **`README.md`** *(chỉnh sửa)*:
  - Đồng bộ mô tả mục Pháp lý & Thuế theo bộ thông số mới.
  - Cập nhật sơ đồ thư mục: bổ sung `config/tax_config.py` và `tests/test_tax.py`; gỡ `data/raw/` và `data/processed/` không tồn tại và không được sử dụng (chỉ giữ `data/sample/`).
  - Cập nhật hướng dẫn chạy kiểm thử `pytest -q` (23 ca kiểm thử).
- **`TAI_LIEU_THUYET_TRINH_VA_GIAI_THICH.md`** *(chỉnh sửa)*:
  - Đồng bộ mục 3.6 (Tab 5 Pháp lý & Thuế) với bộ thông số 5% TNCN + 5% GTGT, ngưỡng 1 tỷ đồng/năm trên Tổng Hoa Hồng, các văn bản pháp lý mới và dòng ước tính tham khảo 12 tháng.
  - Làm rõ mục DNN (`ai/dnn_placeholder.py`) là đặc tả hướng mở rộng trong mã nguồn, chưa tích hợp lên giao diện.
  - Cập nhật mục chạy kiểm thử sang 23 ca test (`pytest -q`).

### 1.2. Bộ Lọc Tháng
- **`services/data_loader.py`** *(chỉnh sửa)*:
  - Bổ sung hàm `get_month_options_from_data(df)` sinh danh sách tháng liên tục `min..max` trực tiếp từ cột `month` (hoặc `date`) của dữ liệu đã nạp, mặc định `"Tất cả"`.
- **`app.py`** *(chỉnh sửa)*:
  - Loại bỏ hoàn toàn logic sinh tháng bằng `datetime.now() - timedelta(days=i*30)`.
  - Nạp dữ liệu gốc trước khi vẽ Sidebar, sinh `month_options` từ chính dữ liệu đã nạp (`2026-05` đến `2026-10` trên bộ sample hiện tại), mặc định `"Tất cả"`, và lọc dữ liệu theo bộ lọc đã chọn.

### 1.3. Kiểm Thử Tự Động
- **`pytest.ini`** *(tạo mới)*:
  - Cấu hình `timeout = 30` mặc định cho mọi lần chạy `pytest` để chống treo vô hạn.
- **`tests/test_api.py`** *(chỉnh sửa)*:
  - Chuyển sang dùng `with TestClient(app) as client:` trong từng test để đóng gọn lifespan/portal của `anyio`/`starlette`, tránh rò rỉ thread gây treo khi kết thúc.
  - Gọi lại `init_cache()` trong khối `finally` của `test_simulate_refresh_endpoint` để không làm biến đổi cache toàn cục cho các test khác.
- **`tests/test_data.py`** *(chỉnh sửa)*:
  - Dùng `unittest.mock.patch("services.data_loader.check_api_health", return_value=False)` để chặn lời gọi mạng thật tới `http://127.0.0.1:8001/health` trong `test_data_loader_local_fallback`, giúp test chạy tức thì và kiểm thử đúng nhánh fallback cục bộ.
  - Bổ sung `test_month_options_from_loaded_data` kiểm tra hàm sinh danh sách tháng từ dữ liệu mẫu.
- **`tests/test_tax.py`** *(tạo mới)*:
  - Kiểm thử hằng số và hàm `compute_tax_simulation()` trong `config/tax_config.py` (tách riêng 5% TNCN và 5% GTGT, ngưỡng 1 tỷ đồng/năm trên hoa hồng, điều kiện ≥ 3 tháng cho dòng ước tính tham khảo 12 tháng, và quy tắc không kích hoạt cảnh báo vượt ngưỡng khi lũy kế thực tế ≤ 1 tỷ).

### 1.4. Đặc Tả DNN
- **`ai/dnn_placeholder.py`** *(chỉnh sửa)*:
  - Thêm chú thích rõ ở đầu file: `# Đặc tả hướng mở rộng, chưa tích hợp vào dashboard/giao diện hiện tại.` (giữ nguyên file, không xóa).

---

## 2. Kết Quả Chạy Kiểm Thử Thực Tế (`pytest -q`)

Lệnh thực thi: `.\venv\Scripts\python.exe -m pytest -q`

```text
.......................                                                  [100%]
============================== warnings summary ===============================
venv\Lib\site-packages\fastapi\testclient.py:1
  D:\fintech-affiliate-ai\venv\Lib\site-packages\fastapi\testclient.py:1: StarletteDeprecationWarning: Using `httpx` with `starlette.testclient` is deprecated; install `httpx2` instead.
    from starlette.testclient import TestClient as TestClient  # noqa

tests/test_data.py::TestDataProcessing::test_handle_negative_and_missing
  D:\fintech-affiliate-ai\services\data_cleaner.py:93: Pandas4Warning: 'Timestamp' is not supported as a fill value for datetime64[s] dtype. In a future version, calling fillna with an incompatible value will raise. Explicitly cast to a common dtype before filling.
    df["date"] = df["date"].fillna(now_ts)

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
23 passed, 2 warnings in 8.34s
```

- **Tổng số test:** 23 passed, 0 failed, 0 timeout.

---

## 3. Các Mục Còn Tồn Đọng (Ngoài Phạm Vi Bước 1)

1. **`Pandas4Warning` tại `services/data_cleaner.py:93`:** `df["date"] = df["date"].fillna(now_ts)` gây cảnh báo tương thích tương lai trên Pandas mới do khác độ phân giải `datetime64[s]` với `Timestamp`; nên chuẩn hóa kiểu dtype khi làm bước làm sạch dữ liệu sau này.
2. **`StarletteDeprecationWarning` từ `fastapi/testclient.py:1`:** Do `starlette 1.9.0` đang chạy cùng `httpx 0.28.1` thay vì `httpx2`; không ảnh hưởng kết quả test hiện tại nhưng có thể cân nhắc nâng cấp môi trường hoặc chuyển sang `httpx.AsyncClient + ASGITransport` khi chuẩn hóa dependencies.
3. **`requirements.txt`:** Chưa liệt kê `pytest` và `pytest-timeout` (hoặc tách `requirements-dev.txt`) cho thành viên khác trong nhóm khi cài môi trường mới.
4. **Hàm `ai/dnn_placeholder.py`:** Hiện chỉ giữ ở mức đặc tả hướng mở rộng, chưa tích hợp lên giao diện.
5. **Đường dẫn mẫu trong `TAI_LIEU_THUYET_TRINH_VA_GIAI_THICH.md:187`:** Còn chứa đường dẫn `cd C:\Users\Admin\...` từ máy cũ, có thể chỉnh thành đường dẫn tương đối ở lần rà soát tài liệu tiếp theo.
