# Kịch bản demo ngắn 3–5 phút

1. Giới thiệu mục tiêu và khung phân tích của bài báo.
2. Mở bản kê dữ liệu: nguồn Kaggle, mã kiểm tra, USD đại diện và dấu hiệu tổng hợp.
3. Chạy run_windows.bat trước buổi bảo vệ; khi demo chỉ mở nhật ký kiểm thử và thời gian đã lưu.
4. Chạy .\run_demo.bat --run "results/runs/20261208T010923Z_1d1bf373" --section C; so sánh chi phí kỳ vọng và CVaR95. Giữ tên chiến lược tiếng Anh như trên slide; không cần trang web.
   Đổi ví dụ: .\run_demo.bat --run "results/runs/20261208T010923Z_1d1bf373" --scenario low --distribution gamma --section C; rồi thêm --scenario high --distribution lognormal.
5. Mở kết quả tối ưu: ngân sách, hàm mục tiêu và các giá trị khởi tạo đánh giá khác nhóm lựa chọn.
6. Nêu phân tích độ nhạy, loại bỏ thành phần và giới hạn dữ liệu/bất định Monte Carlo.
7. Kết thúc bằng mã lần chạy và báo cáo. Kịch bản đầy đủ, thuật ngữ và dự phòng ở Huong_dan_demo.docx.
