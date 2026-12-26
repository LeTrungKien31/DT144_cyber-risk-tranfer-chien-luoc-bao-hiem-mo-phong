# HƯỚNG DẪN THUYẾT TRÌNH DEMO DT144 — 5–8 PHÚT

Tên đề tài: Cyber risk transfer và chiến lược bảo hiểm mô phỏng.

Mã lần chạy: 20261208T005522Z_8b18ce69. Tất cả lệnh dưới đây cố định mã này; không trộn số liệu của bản cũ.

Dùng cùng DT144_Bao_ve.pptx và Huong_dan_thuyet_trinh.docx. Demo bằng cửa sổ dòng lệnh, không mở trang web, không tải dữ liệu lên mạng và không cần dịch vụ AI.

Giữ tên chiến lược Risk Retention, Cyber Control, Cyber Insurance, Control + Insurance bằng tiếng Anh; phần giải thích dùng tiếng Việt. Đọc bảng thuật ngữ trước khi tập nói.

# Thuật ngữ thống nhất — phần 1

Chuyển giao rủi ro mạng (cyber risk transfer): chuyển một phần hậu quả tài chính sang bên khác theo hợp đồng.

Cyber Control: chiến lược đầu tư biện pháp bảo vệ để giảm tần suất hoặc mức thiệt hại. Không đổi nhãn này thành Control hay Bảo vệ ở biểu đồ khác.

Risk Retention: chiến lược tự giữ rủi ro. Cyber Insurance: chiến lược mua bảo hiểm mạng. Control + Insurance: chiến lược kết hợp bảo vệ và bảo hiểm. Giữ nguyên bốn tên tiếng Anh trong slide và demo.

Tần suất (frequency): số sự cố trong một năm. Mức thiệt hại (severity): tổn thất của một sự cố.

Tổn thất trước bảo hiểm (gross loss); khoản chi trả (payout); tổn thất giữ lại (retained loss): phần tổ chức vẫn phải chịu sau bảo hiểm.

Phí bảo hiểm (premium); mức khấu trừ (deductible); hạn mức lớp tổn thất (layer limit): hạn mức áp dụng trước tỷ lệ chi trả.

# Thuật ngữ thống nhất — phần 2

Đồng bảo hiểm (coinsurance): cơ chế chia sẻ tổn thất; q trong mô hình là tỷ lệ bên bảo hiểm chi trả.

Hợp đồng theo tổng tổn thất năm (annual aggregate): khấu trừ và hạn mức áp dụng một lần trên tổng tổn thất cả năm, không cho từng sự cố.

Chi phí kỳ vọng (expected cost), ký hiệu E[C]: bình quân tổng chi phí bảo vệ, phí bảo hiểm và tổn thất giữ lại.

VaR (Value at Risk): ngưỡng phân vị của tổng chi phí. CVaR (Conditional Value at Risk), dùng theo Expected Shortfall: bình quân đúng phần đuôi trên, có trọng số biên khi cần.

Rủi ro còn lại (residual risk): trong đồ án là tỷ số kỳ vọng tổn thất giữ lại trên kỳ vọng tổn thất ban đầu, không phải tổng chi phí.

Khoảng tin cậy (confidence interval), viết tắt CI: CI95 dùng mức 95%. Cột ± CI95 là nửa độ rộng khoảng Student-t qua các lần chạy độc lập.

# Thuật ngữ thống nhất — phần 3

Giá trị khởi tạo ngẫu nhiên (seed): số xác định luồng sinh ngẫu nhiên; cùng giá trị và cấu hình cho phép tái lập kết quả.

Phân tích độ nhạy (sensitivity analysis): thay từng tham số. Phân tích loại bỏ thành phần (ablation analysis): bỏ từng cơ chế để đo đóng góp trong mô hình.

Rủi ro mô hình (model risk): kết luận có thể thay đổi khi chọn phân phối hoặc giả định khác. AIC là tiêu chí so sánh độ phù hợp tương đối, không chứng minh mô hình đúng thực tế.

Biến đại diện (proxy): số dùng thay cho đại lượng chưa đo trực tiếp. USD đại diện không phải giá trị bồi thường đã được xác minh.

Bản dữ liệu lưu trên máy (local snapshot); mã kiểm tra SHA-256 (checksum): dùng để nhận diện đúng tệp, không chứng minh tính xác thực của từng bản ghi.

Bốn thách thức của bài báo: Coverage (phạm vi bảo hiểm), Solvency (khả năng thanh toán), Data Collection (thu thập dữ liệu), Incentives (cơ chế khuyến khích). Đây không phải bốn chiến lược mô phỏng.

# Thuật ngữ thống nhất — phần 4

Tên đề tài, tên bài báo, tên chiến lược, Monte Carlo, Poisson, Lognormal, Gamma, Pareto, Student-t, VaR, CVaR, AIC, CI, Python, CSV và lệnh/tên tệp được giữ nguyên. Không dịch các cờ lệnh hoặc tên cột dữ liệu.

# 1. Chuẩn bị trước buổi bảo vệ

Mở PowerShell tại thư mục chứa README.md và run_demo.bat. Phóng to chữ, tắt thông báo; mở sẵn slide PDF và thư mục kết quả. Điền tên nhóm/GVHD trước khi nộp.

Nếu chưa có môi trường, chạy trước buổi bảo vệ từng lệnh riêng: python -m venv .venv; tiếp theo .venv\Scripts\python -m pip install -r requirements-lock.txt.

Đặt bản dữ liệu Kaggle đã có tại data/raw/ugransome.csv. Không đưa khóa truy cập vào dự án; không gọi dữ liệu tổng hợp là quan sát thực.

Chạy toàn bộ quy trình trước buổi bảo vệ bằng .\run_windows.bat. Mỗi lần tạo thư mục mới; results/latest.json chỉ cập nhật khi mọi bước thành công. Không cần chạy lại toàn quy trình khi demo.

Lệnh demo nhanh: .\run_demo.bat --run "results/runs/20261208T005522Z_8b18ce69" --section C

Bỏ --section để in đủ A–E; chọn một chữ A/B/C/D/E để chỉ in mục cần chiếu. Lệnh chỉ đọc kết quả đã lưu, không mô phỏng lại hoặc mở máy chủ.

Giữ nguyên cờ lệnh: --run chọn thư mục kết quả; --section chọn mục; --scenario chọn low/medium/high; --distribution chọn gamma/lognormal. Không dịch tên cột, đường dẫn và cờ khi nhập.

# 2. A. Tổng quan và dữ liệu — 45 giây

Nhập: .\run_demo.bat --run "results/runs/20261208T005522Z_8b18ce69" --section A

Nói: “Đồ án so sánh Risk Retention, Cyber Control, Cyber Insurance và Control + Insurance để cân bằng chi phí kỳ vọng với rủi ro còn lại.”

Nguồn đã ghi nhận: UGRansome; 149043 bản ghi, 14 thuộc tính; ô thiếu: 0; dòng trùng: 0.

Chỉ vào SHA-256 để xác nhận đúng tệp, không đọc hết mã. Mã kiểm tra không chứng minh từng bản ghi là thật.

Với UGRansome, USD là biến đại diện mức thiệt hại, không phải hồ sơ bồi thường độc lập; bộ dữ liệu có dấu hiệu tổng hợp. Phiên bản, giấy phép, ngày tải chưa xác minh phải nói rõ; ngày xử lý không thay ngày tải.

# 3. B. Mô hình và giả định — 60 giây

Nhập: .\run_demo.bat --run "results/runs/20261208T005522Z_8b18ce69" --section B

Nói theo chuỗi: kiểm tra dữ liệu → ước lượng phân phối mức thiệt hại → ghép tần suất giả định → Monte Carlo → áp dụng chiến lược → tính chỉ số.

Số năm mỗi tổ hợp: 20000; giá trị khởi tạo: [42, 123, 2026]; lambda cơ sở: 0.9.

Mỗi năm N ~ Poisson(lambda); tổng tổn thất bằng tổng thiệt hại của N sự cố. Cyber Control giảm tần suất và/hoặc mức thiệt hại. Các chiến lược dùng chung sự cố tiềm năng để giảm nhiễu so sánh.

Khoản chi trả = q × min(max(tổn thất − khấu trừ, 0), hạn mức). Tổn thất giữ lại = tổn thất trước bảo hiểm − khoản chi trả. Tổng chi phí = chi phí bảo vệ + phí bảo hiểm sau giảm phí + tổn thất giữ lại.

Hợp đồng theo tổng tổn thất năm; hạn mức đứng trước tỷ lệ q nên khoản trả tối đa là q nhân hạn mức. Lambda không suy từ số dòng vì thiếu số tổ chức và thời gian theo dõi. Hiệu quả bảo vệ, phí và điều khoản là giả định.

# 4. C. Kết quả và sự đánh đổi — 90 giây

Nhập: .\run_demo.bat --run "results/runs/20261208T005522Z_8b18ce69" --section C

Nói điều kiện trước số liệu: Gamma / Cao. Số sau là trung bình giữa các lần chạy, không phải quan sát doanh nghiệp thực.

E[C] là chi phí kỳ vọng; VaR95 là ngưỡng phân vị 95%, không phải chi phí lớn nhất. CVaR95 là bình quân đúng 5% năm có tổng chi phí cao nhất. Rủi ro còn lại là kỳ vọng tổn thất giữ lại chia kỳ vọng tổn thất ban đầu.

Cyber Control: E[C]=33,396.85, VaR95=102,050.22, CVaR95=147,934.74 USD đại diện/năm; rủi ro còn lại=44.80%.

Control + Insurance: E[C]=37,238.01, VaR95=48,905.02, CVaR95=54,754.03 USD đại diện/năm; rủi ro còn lại=14.70%.

Cyber Insurance: E[C]=28,808.97, VaR95=44,687.03, CVaR95=76,745.02 USD đại diện/năm; rủi ro còn lại=26.32%.

Risk Retention: E[C]=41,068.60, VaR95=176,870.34, CVaR95=254,640.21 USD đại diện/năm; rủi ro còn lại=100.00%.

Chọn hai dòng để nói, không đọc cả bảng. Nêu chiến lược có chi phí kỳ vọng thấp nhất và chiến lược có CVaR95 thấp nhất; nếu khác nhau thì đó là sự đánh đổi chi phí–rủi ro.

Cột ± CI95 là nửa độ rộng khoảng tin cậy Student-t giữa các lần chạy. Khoảng này chỉ đo nhiễu Monte Carlo, chưa gồm bất định dữ liệu/tham số; thứ hạng trung bình chưa chứng minh ý nghĩa thống kê.

Terminal dùng dấu chấm thập phân, dấu phẩy hàng nghìn; slide dùng định dạng Việt Nam và có thể đổi sang nghìn/triệu USD đại diện. Phải quy về cùng đơn vị khi đối chiếu.

# 5. Đổi kịch bản và phân phối — 45 giây

Giữ Gamma, đổi sang rủi ro thấp: .\run_demo.bat --run "results/runs/20261208T005522Z_8b18ce69" --scenario low --distribution gamma --section C

Giữ rủi ro cao, đổi sang Lognormal: .\run_demo.bat --run "results/runs/20261208T005522Z_8b18ce69" --scenario high --distribution lognormal --section C

Nói: “Kết luận phụ thuộc kịch bản và phân phối mức thiệt hại. Khi đổi mô hình, quy mô chi phí và thứ hạng có thể thay đổi.” Chỉ vào bộ lọc trước khi đọc số mới.

AIC thấp chỉ phản ánh độ phù hợp tương đối trong mẫu ước lượng. Không khẳng định Gamma đúng thực tế hoặc giấu các kết quả Lognormal bất ổn.

Quay về bảng trên slide: .\run_demo.bat --run "results/runs/20261208T005522Z_8b18ce69" --scenario high --distribution gamma --section C

# 6. D. Bốn thách thức của bài báo — 45 giây

Nhập: .\run_demo.bat --run "results/runs/20261208T005522Z_8b18ce69" --section D

Bài báo là nghiên cứu lịch sử/khái niệm. Bốn thách thức là góc phân tích, không phải bốn chiến lược mô phỏng.

Phạm vi bảo hiểm: khoản chi trả, tỷ lệ tổn thất được chuyển giao, khoảng trống và chạm hạn mức.

Khả năng thanh toán: VaR/CVaR khoản chi trả đại diện áp lực chi trả; thiếu vốn, dự phòng và tái bảo hiểm nên chưa chứng minh bên bảo hiểm đủ khả năng thanh toán.

Thu thập dữ liệu: nguồn, chất lượng, mã kiểm tra và độ phù hợp phân phối. Cơ chế khuyến khích: hiệu quả bảo vệ và giảm phí giả định thay đổi chi phí/rủi ro.

Phân biệt CVaR khoản chi trả của bên bảo hiểm với CVaR tổng chi phí của tổ chức. Tên hàm/cột in ở phần đối chiếu là định danh kỹ thuật, không đọc nguyên văn.

# 7. E. Phân tích mở rộng — 60 giây

Nhập: .\run_demo.bat --run "results/runs/20261208T005522Z_8b18ce69" --section E

Độ nhạy: thay một tham số, giữ các phần còn lại. Loại bỏ thành phần: bỏ tác động giảm tần suất, giảm mức thiệt hại, bảo hiểm hoặc giảm phí để đo đóng góp trong mô hình.

Bỏ bảo hiểm thì bỏ cả phí; bỏ riêng tác động bảo vệ vẫn giữ chi phí bảo vệ. Các phân tích này và tối ưu dùng mô hình cơ sở trong cấu hình, không tự đổi sang Gamma theo C. Hội tụ đi theo bộ lọc bảng C.

Tối ưu: ngân sách 35000.0; trọng số rủi ro 0.1; mục tiêu E[C] + trọng số × CVaR95; chi phí cố định không vượt ngân sách.

Giá trị khởi tạo đánh giá riêng: [10042, 10123, 12026]. Chỉ tốt nhất trong lưới thử; ngân sách không phải trần tổn thất năm.

Hội tụ: xem cả CVaR95 và khoảng tin cậy khi tăng số năm mô phỏng. Không gộp các cỡ mẫu dùng lại giá trị khởi tạo thành các lần độc lập; không chọn riêng kết quả đẹp.

# 8. Kết luận và giới hạn — 30 giây

Nói: “Khung thực nghiệm giúp so sánh chi phí và rủi ro đuôi dưới các giả định rõ ràng. Chiến lược phù hợp phụ thuộc kịch bản, phân phối, giá bảo vệ/bảo hiểm và mức chấp nhận rủi ro.”

Giới hạn: USD đại diện; thiếu mã hồ sơ bồi thường và mức phơi nhiễm; dấu hiệu tổng hợp; Poisson độc lập; tham số giả định; số lần chạy ít, khoảng tin cậy có điều kiện.

Đóng góp là khung so sánh tái lập, có mẫu mô phỏng, kiểm thử và phân tích mở rộng. Không tuyên bố tái tạo chính xác kết quả số hoặc tốt hơn bài báo lịch sử.

# 9. Phản biện ngắn

Dữ liệu có thật không: tệp Kaggle bên ngoài là dữ liệu dẫn xuất có dấu hiệu tổng hợp; USD là biến đại diện. Không coi từng dòng là hồ sơ bồi thường độc lập.

Vì sao không dùng học máy: đây là bài toán quyết định rủi ro; mô phỏng và phân tích quyết định phù hợp trực tiếp, không có nhiệm vụ phân loại riêng.

CVaR khi có nhiều số 0: lấy đúng phần đuôi và trọng số biên. Với 99 số 0 và một tổn thất 100, CVaR95 bằng 20; có kiểm thử hồi quy.

Kiểm thử đạt chưa chứng minh giả định đúng thực tế. Khoảng tin cậy hẹp chưa chứng minh bên bảo hiểm đủ vốn hoặc chiến lược luôn tốt nhất.

Giảm rủi ro còn lại chưa chắc giảm tổng chi phí vì phải trả chi phí bảo vệ và phí bảo hiểm.

# 10. Dự phòng và kiểm tra cuối

Bản terminal tĩnh: D:/DA_ATBMHTTT/Cyber_Risk_Transfer/cyber_risk_transfer/results/runs/20261208T005522Z_8b18ce69/report/Ket_qua_terminal.txt. Nếu lệnh lỗi, mở bản này cùng PDF và phụ lục; không sửa số tay.

Nếu thiếu tệp hoặc sai đường dẫn: dừng, đọc lỗi, kiểm tra thư mục dự án và --run. Không thay bằng số tự tạo. Có thể dùng .venv\Scripts\python scripts/demo_terminal.py với cùng các cờ để bỏ qua .bat.

Quay video: giới thiệu mã lần chạy; trình diễn A → B → C → đổi điều kiện → D → E → kết luận. Đây là kịch bản ghi hình, không khẳng định video đã được quay.

Kiểm tra PowerPoint/Word và máy chiếu; điền thông tin nhóm; xác minh điều kiện sử dụng/phiên bản/ngày tải. Khi chạy lại quy trình phải lấy slide, hướng dẫn và số của cùng mã mới.