# HƯỚNG DẪN DEMO DT144 — 5–8 PHÚT

Mã lần chạy: 20261207T214622Z_83652067. Đọc số từ đúng run này; không lấy lời thoại/số đo của bản cũ.

Demo chính chạy trong terminal, không mở web, không upload dữ liệu. Tài liệu bổ sung cho Huong_dan_thuyet_trinh.docx theo slide. Tập nói theo ý của mình; không đọc nguyên văn.

Bài mẫu BiModalNet chỉ tham khảo mạch trình bày. Không chuyển mô hình, dữ liệu hay Accuracy/AUROC của bài mẫu sang DT144.

# 1. Chuẩn bị và khởi động

Mở PowerShell tại thư mục chứa README.md và run_windows.bat. Nếu chưa có môi trường: python -m venv .venv; sau đó .venv\Scripts\python -m pip install -r requirements-lock.txt.

Workflow chuẩn: đặt snapshot Kaggle sẵn có ở data/raw/ugransome.csv. Không đặt credential vào repo. Kiểm tra checksum; không gọi synthetic demo là dữ liệu thực.

Chạy lại toàn bộ: .\run_windows.bat. Mỗi lần có run ID mới; results/latest.json chỉ đổi sau khi các bước thành công. Pipeline log giữ lệnh/tests/runtime.

Hiện kết quả ngay trong terminal: .\run_demo.bat --run "results/runs/20261207T214622Z_83652067". Script chỉ đọc run đã lưu, không chạy server hay gọi API. Phóng to chữ terminal; không cần chiếu toàn bộ code.

Để dễ chiếu: .\run_demo.bat --run "results/runs/20261207T214622Z_83652067" --section C chỉ in bảng kết quả; đổi C thành A/B/D/E khi trình bày phần tương ứng. --section E in các phân tích mở rộng. Không cần kéo qua toàn bộ dữ liệu.

Đọc cố định run của tài liệu này: .\run_demo.bat --run "results/runs/20261207T214622Z_83652067" --scenario high --distribution gamma. Kéo lên mục A rồi trình bày A → E. Đơn vị số trong terminal là USD proxy/năm; slide có thể đổi sang nghìn/triệu và ghi rõ.

# 2. A. Tổng quan — vấn đề và mục tiêu (45 giây)

Đọc mục A trong terminal. Nói: “Em nghiên cứu quyết định phân bổ giữa control, tự giữ và insurance để cân bằng chi phí bình quân và rủi ro đuôi.”

Bốn chiến lược: self-retention giữ toàn bộ loss; control trả fixed cost để giảm frequency/severity; insurance chuyển một phần loss theo policy; kết hợp dùng cả hai, không loại hết residual risk.

Nguồn dữ liệu của run: UGRansome; 149043 records, 14 thuộc tính; missing cells=0, duplicate rows=0.

Trong workflow UGRansome, USD là severity proxy, không phải claims độc lập và dataset có synthetic signatures. Với CSV tùy chọn, phải đánh giá nguồn/ý nghĩa cột riêng. Version/license/ngày tải chưa xác minh thì nói rõ; ngày prepare không thay ngày tải.

# 3. B. Mô hình — sơ đồ Monte Carlo (60 giây)

Chỉ lần lượt vào sơ đồ: validate/làm sạch → fit severity → ghép frequency giả định → Monte Carlo → control/insurance → metric → so sánh.

Cấu hình của run: n_simulations=20000; seeds=[42, 123, 2026]; base lambda=0.9. Frequency không estimate từ số records vì thiếu exposure denominator.

Mỗi năm N ~ Poisson(lambda); gross là tổng severity của N incidents. Control giảm frequency và/hoặc severity. Common random numbers bằng Poisson thinning dùng chung incident tiềm năng để so sánh strategy công bằng trong cùng seed/model/n/envelope.

Payout = coinsurance × min(max(gross − deductible,0), layer limit). Retained = gross − payout. Total cost = control cost + effective premium + retained. Policy annual aggregate; limit trước coinsurance.

AIC thấp chỉ là fit tương đối in-sample; không suy ra Gamma chắc chắn đúng ngoài thực tế. Lognormal có thể cho tail xa mẫu quan sát.

# 4. C. Kết quả — cách đọc bảng terminal (90 giây)

Luôn nói model/scenario/đơn vị trước khi đọc số: Gamma / Cao. Các số sau là mean qua seed, không phải quan sát tổ chức thực.

1) Expected cost: chi phí bình quân gồm fixed costs và retained loss. 2) VaR95: ngưỡng phân vị 95%, không phải loss cực đại.

3) CVaR95: trung bình đúng 5% năm có total cost xấu nhất. 4) Residual risk: retained cyber loss chia baseline gross loss; không cộng fixed costs.

Control: E[C]=33,396.85, VaR95=102,050.22, CVaR95=147,934.74 USD proxy/năm; residual=44.80%.

Control + Bảo hiểm: E[C]=37,238.01, VaR95=48,905.02, CVaR95=54,754.03 USD proxy/năm; residual=14.70%.

Bảo hiểm: E[C]=28,808.97, VaR95=44,687.03, CVaR95=76,745.02 USD proxy/năm; residual=26.32%.

Tự giữ rủi ro: E[C]=41,068.60, VaR95=176,870.34, CVaR95=254,640.21 USD proxy/năm; residual=100.00%.

So cả chi phí và CVaR: mean thấp chưa chắc tail thấp. CI Student-t đo Monte Carlo variability giữa seed, chưa đo uncertainty của data/fit; thứ hạng mô tả không tự chứng minh significance.

Chạy .\run_demo.bat --run "results/runs/20261207T214622Z_83652067" --scenario low --distribution gamma --section C; sau đó .\run_demo.bat --run "results/runs/20261207T214622Z_83652067" --scenario high --distribution lognormal --section C. Chỉ ra metric/ranking thay đổi; không nói một strategy luôn tốt nhất. CSV gốc nằm trong raw_results của run đã in ở đầu màn hình.

# 5. D. Bốn thách thức — liên hệ paper (75 giây)

Paper là nghiên cứu lịch sử/khái niệm sử dụng dữ liệu thứ cấp. Bốn thách thức là góc phân tích; bốn strategy là phương án mô phỏng, không phải cùng một danh sách.

Phạm vi bảo hiểm (Coverage): Hợp đồng chuyển được bao nhiêu tổn thất, còn lại khoảng trống nào? Hàm: src/insurance.py: apply_insurance, coverage_summary. Metric: deductible, coverage_limit, coinsurance, mean_payout, coverage_ratio/gap, limit_hit_rate. Hình: figures/framework_coverage.png. Giới hạn: Annual aggregate; limit trước coinsurance. Không mô hình mọi exclusion hợp đồng.

Khả năng thanh toán (Solvency): Khoản chi trả lớn gây áp lực như thế nào cho bên bảo hiểm? Hàm: src/metrics.py: summarize_payout_tail, var, cvar. Metric: payout_var95/99, payout_cvar95/99, loss_ratio_proxy. Hình: figures/framework_payout_tail.png. Giới hạn: Chỉ proxy áp lực chi trả. Thiếu vốn/dự phòng/reinsurance nên không kết luận insurer đủ khả năng thanh toán.

Thu thập dữ liệu (Data Collection): Dữ liệu nào được dùng, chất lượng và mức độ phù hợp ra sao? Hàm: src/data_quality.py: load_ugransome, quality_report, clean_ugransome; src/loss_models.py: fit_candidate_distributions. Metric: records, missing/duplicate/invalid USD, SHA-256, AIC, parameters. Hình: figures/eda/distribution_fit.png. Giới hạn: UGRansome dẫn xuất có synthetic signatures; USD là severity proxy, không phải claims độc lập; thiếu exposure để estimate frequency.

Cơ chế khuyến khích (Incentives): Control và giảm phí giả định thay đổi chi phí và rủi ro giữ lại thế nào? Hàm: src/control.py: controlled_frequency, apply_severity_control, discounted_premium; src/experiment.py: run_experiment. Metric: frequency/severity reduction, control_cost, premium_discount_rate, expected_cost, residual_risk. Hình: figures/framework_incentives.png. Giới hạn: Hiệu quả control và quan hệ giảm phí là assumption; không nhận diện quan hệ nhân quả từ dữ liệu này.

Phân biệt payout CVaR của insurer với total-cost CVaR của tổ chức. Payout-tail proxy thiếu dữ liệu vốn/dự phòng nên không chứng minh insurer đủ khả năng thanh toán. Terminal ghi mapping; hình minh họa có sẵn trong thư mục figures, không cần web.

# 6. E. Phân tích mở rộng (75 giây)

Đọc mục E / Sensitivity: một lần thay một tham số, giữ các phần còn lại; khảo sát frequency, severity, effectiveness, cost, premium, deductible và limit.

Đọc Ablation: full so với bỏ frequency effect, severity effect, insurance hoặc discount. Bỏ insurance thì bỏ cả premium; bỏ effect đơn lẻ giữ control cost.

Đối chiếu bảng từng seed tại C và convergence tại E. Paired CI chi tiết ở raw_results/paired_comparisons_ci95.csv. Không gộp các mức n thành runs độc lập. CI/mean còn dao động thì báo chưa ổn định; không chọn chỉ mức n đẹp.

Sensitivity/ablation/optimization hiện dùng baseline ghi trong config (không tự đổi thành Gamma theo filter). Convergence/paired results có hai distributions và đi theo filter.

Optimizer: budget=35000.0, risk_weight=0.1. Objective E[C]+weight×CVaR95; fixed costs <= budget; retained loss vẫn có thể vượt budget. Evaluation seeds=[10042, 10123, 12026] tách selection seeds.

Chỉ kết luận phương án tốt nhất trong grid theo giả định, không phải global optimum liên tục hoặc báo giá bảo hiểm thật.

# 7. Thảo luận, giới hạn và kết luận (30 giây)

Kết luận: quyết định phụ thuộc scenario, severity model, giá control/policy và risk appetite. Giữ cả các kết quả bất ổn để thể hiện model risk.

Giới hạn: USD proxy; thiếu claims ID và exposure; synthetic signatures; Poisson độc lập bỏ qua systemic risk; parameters giả định; AIC in-sample; ba seed ít và CI có điều kiện.

Đóng góp là khung so sánh tái lập được với raw samples, metric tests, controlled streams, CI, sensitivity/ablation và optimizer đánh giá riêng. Không tuyên bố tốt hơn paper lịch sử.

# 8. Câu hỏi phản biện thường gặp

Hỏi: Vì sao không dùng ML? Trả lời: đây là bài toán ra quyết định rủi ro, Monte Carlo/decision analysis giải quyết trực tiếp; không có classification task nên Accuracy không phù hợp.

Hỏi: Dữ liệu có thật không? Trả lời: dùng file Kaggle bên ngoài, nhưng UGRansome là dẫn xuất có synthetic signatures; USD là proxy. Annual samples và policy/control là mô phỏng/assumptions.

Hỏi: Tái lập được gì? Trả lời: vận dụng có chọn lọc bốn thách thức của paper; mô hình tính toán là extension, không tái tạo thuật toán hoặc numerical benchmark của paper.

Hỏi: CVaR khi nhiều zero? Trả lời: empirical Expected Shortfall lấy đúng tail mass và biên phân số; 99 zero + một loss 100 cho CVaR95=20. Có regression test.

Hỏi: Vì sao tách evaluation seeds? Trả lời: không báo lại chính noise đã dùng chọn phương án. Tuy nhiên khác seed chưa thay thế external validation.

Hỏi: VaR/CVaR có chứng minh solvency? Trả lời: không; chỉ payout-tail proxy, thiếu capital/reserves/reinsurance.

Hỏi: Giảm rủi ro còn lại có luôn giảm cost? Trả lời: không, vì phải cộng control cost và premium; phải đọc cả expected cost và tail metrics.

Hỏi: Tại sao không estimate frequency? Trả lời: dataset không có exposure denominator của một tổ chức/năm. Lambda là assumption và được sensitivity.

Hỏi: Tests pass có nghĩa mô hình đúng thực tế? Trả lời: tests kiểm tra code và bất biến toán/tài chính; không xác nhận assumptions là thực tế doanh nghiệp.

# 9. Dự phòng và checklist trước buổi bảo vệ

Mở sẵn PDF slide, Word report và folder run. Bản terminal tĩnh: <run>/report/Ket_qua_terminal.txt. Nếu terminal trục trặc, dùng bản này và phụ lục; không sửa số tay.

Bổ sung tên nhóm/lớp/giảng viên, xác minh snapshot terms/version/ngày tải; xem native Word/PowerPoint và số trang thực tế theo yêu cầu giảng viên.

Khi quay video: giới thiệu run ID, quay terminal A → B → C → D → E và kết luận. Không bắt buộc chạy lại pipeline giữa buổi bảo vệ. Đây là kịch bản ghi hình, không phải khẳng định đã quay video.

Không nói: “dữ liệu hoàn toàn thực”, “mỗi dòng là claim”, “Gamma chắc chắn đúng”, “đã chứng minh insurer đủ vốn”, “luôn tốt nhất”, “global optimum” hoặc “CI là toàn bộ bất định thực tế”.