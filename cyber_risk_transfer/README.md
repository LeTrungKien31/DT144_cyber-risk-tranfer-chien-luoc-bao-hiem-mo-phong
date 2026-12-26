# DT144 – Chuyển giao rủi ro mạng

Dự án dùng mô phỏng Monte Carlo để so sánh chi phí và rủi ro còn lại khi doanh nghiệp tự chịu tổn thất, đầu tư vào biện pháp bảo mật hoặc mua bảo hiểm mạng.

## Cài đặt trên Windows

Cài Python 3.11, mở PowerShell tại thư mục chứa `run_windows.bat` và chạy

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
```

## Chạy mô phỏng

Kiểm tra tệp dữ liệu `data/raw/ugransome.csv`. Nếu thiếu, xem [DATASET_NOTICE.md](DATASET_NOTICE.md).

```powershell
.\run_windows.bat
```

Chương trình lưu bảng kết quả, biểu đồ và báo cáo trong `results/runs/`.

## Xem kết quả

Nếu đã có kết quả mô phỏng, bạn có thể chạy trực tiếp một trong hai lệnh sau.

```powershell
# Xem demo trong PowerShell
.\run_demo.bat

# Mở giao diện web trên trình duyệt
.\.venv\Scripts\python.exe -m streamlit run dashboard.py
```
