# Hướng dẫn thuyết trình DT144

Mã lần chạy: `20261208T012720Z_3aa84e7e`

24 slide chính + 5 phụ lục · khoảng 16,8 phút. Lời thoại dùng để tập, không đọc nguyên văn.

## Thuật ngữ thống nhất — phần 1

Chuyển giao rủi ro mạng (cyber risk transfer): chuyển một phần hậu quả tài chính sang bên khác theo hợp đồng.

Cyber Control: chiến lược đầu tư biện pháp bảo vệ để giảm tần suất hoặc mức thiệt hại. Không đổi nhãn này thành Control hay Bảo vệ ở biểu đồ khác.

Risk Retention: chiến lược tự giữ rủi ro. Cyber Insurance: chiến lược mua bảo hiểm mạng. Control + Insurance: chiến lược kết hợp bảo vệ và bảo hiểm. Giữ nguyên bốn tên tiếng Anh trong slide và demo.

Tần suất (frequency): số sự cố trong một năm. Mức thiệt hại (severity): tổn thất của một sự cố.

Tổn thất trước bảo hiểm (gross loss); khoản chi trả (payout); tổn thất giữ lại (retained loss): phần tổ chức vẫn phải chịu sau bảo hiểm.

Phí bảo hiểm (premium); mức khấu trừ (deductible); hạn mức lớp tổn thất (layer limit): hạn mức áp dụng trước tỷ lệ chi trả.

## Thuật ngữ thống nhất — phần 2

Đồng bảo hiểm (coinsurance): cơ chế chia sẻ tổn thất; q trong mô hình là tỷ lệ bên bảo hiểm chi trả.

Hợp đồng theo tổng tổn thất năm (annual aggregate): khấu trừ và hạn mức áp dụng một lần trên tổng tổn thất cả năm, không cho từng sự cố.

Chi phí kỳ vọng (expected cost), ký hiệu E[C]: bình quân tổng chi phí bảo vệ, phí bảo hiểm và tổn thất giữ lại.

VaR (Value at Risk): ngưỡng phân vị của tổng chi phí. CVaR (Conditional Value at Risk), dùng theo Expected Shortfall: bình quân đúng phần đuôi trên, có trọng số biên khi cần.

Rủi ro còn lại (residual risk): trong đồ án là tỷ số kỳ vọng tổn thất giữ lại trên kỳ vọng tổn thất ban đầu, không phải tổng chi phí.

Khoảng tin cậy (confidence interval), viết tắt CI: CI95 dùng mức 95%. Cột ± CI95 là nửa độ rộng khoảng Student-t qua các lần chạy độc lập.

## Thuật ngữ thống nhất — phần 3

Giá trị khởi tạo ngẫu nhiên (seed): số xác định luồng sinh ngẫu nhiên; cùng giá trị và cấu hình cho phép tái lập kết quả.

Phân tích độ nhạy (sensitivity analysis): thay từng tham số. Phân tích loại bỏ thành phần (ablation analysis): bỏ từng cơ chế để đo đóng góp trong mô hình.

Rủi ro mô hình (model risk): kết luận có thể thay đổi khi chọn phân phối hoặc giả định khác. AIC là tiêu chí so sánh độ phù hợp tương đối, không chứng minh mô hình đúng thực tế.

Biến đại diện (proxy): số dùng thay cho đại lượng chưa đo trực tiếp. USD đại diện không phải giá trị bồi thường đã được xác minh.

Bản dữ liệu lưu trên máy (local snapshot); mã kiểm tra SHA-256 (checksum): dùng để nhận diện đúng tệp, không chứng minh tính xác thực của từng bản ghi.

Bốn thách thức của bài báo: Coverage (phạm vi bảo hiểm), Solvency (khả năng thanh toán), Data Collection (thu thập dữ liệu), Incentives (cơ chế khuyến khích). Đây không phải bốn chiến lược mô phỏng.

## Thuật ngữ thống nhất — phần 4

Tên đề tài, tên bài báo, tên chiến lược, Monte Carlo, Poisson, Lognormal, Gamma, Pareto, Student-t, VaR, CVaR, AIC, CI, Python, CSV và lệnh/tên tệp được giữ nguyên. Không dịch các cờ lệnh hoặc tên cột dữ liệu.

## Slide 01 — Trang mở đầu

Thời lượng: 25 giây.

Ý cần giữ: Giới thiệu đúng tên đề tài, phạm vi và tài liệu nền.

Lời nói gợi ý: Tên đề tài là Cyber risk transfer và chiến lược bảo hiểm mô phỏng. Đồ án vận dụng khung phân tích của bài báo A history of cyber risk transfer và bổ sung mô hình Monte Carlo để đánh giá bốn chiến lược quản trị rủi ro trong ba kịch bản.

Truy nguyên số liệu: 144.docx; metadata.json → config

## Slide 02 — Cơ sở lý thuyết về quản trị và chuyển giao rủi ro mạng

Thời lượng: 40 giây.

Ý cần giữ: Trình bày định nghĩa trước khi giới thiệu thực nghiệm.

Lời nói gợi ý: Quản trị rủi ro mạng gồm ba cơ chế chính. Tự giữ rủi ro là tổ chức tự chịu tổn thất. Biện pháp bảo vệ làm giảm tần suất hoặc mức thiệt hại. Bảo hiểm mạng chuyển một phần hậu quả tài chính theo điều khoản hợp đồng. Ba cơ chế có thể kết hợp, nhưng chuyển giao không đồng nghĩa loại bỏ hoàn toàn rủi ro.

Truy nguyên số liệu: docs/paper_mapping.md; docs/assignment_alignment.md

## Slide 03 — Khung lý thuyết của bài báo nền

Thời lượng: 45 giây.

Ý cần giữ: Phân biệt đóng góp từ bài báo và đóng góp định lượng của đồ án.

Lời nói gợi ý: Bài báo nền không đưa ra một thuật toán Monte Carlo để sao chép. Tác giả phân tích lịch sử chuyển giao rủi ro qua bốn thách thức này. Em tái lập có chọn lọc cách tổ chức vấn đề, rồi chuyển thành các đại lượng có thể tính. Phạm vi bảo hiểm được thể hiện qua khoản chi trả và khoảng trống bảo hiểm. Khả năng thanh toán chỉ được xem xét gián tiếp qua các khoản chi trả cực đoan, chưa có mô hình vốn đầy đủ của bên bảo hiểm.

Truy nguyên số liệu: docs/paper_mapping.md

Điểm dễ bị hỏi / cần nói chính xác: Không nói đã tái tạo chính xác kết quả số của bài báo.

## Slide 04 — Khoảng trống và phạm vi nghiên cứu của đồ án

Thời lượng: 35 giây.

Ý cần giữ: Nêu khoảng trống của sản phẩm thực nghiệm DT144, không phóng đại tính mới.

Lời nói gợi ý: Bài báo cung cấp góc nhìn lịch sử về chuyển giao rủi ro. Đồ án bổ sung một thí nghiệm định lượng, có so sánh công bằng và lưu đủ bằng chứng. Việc bài báo không chạy Monte Carlo không phải thiếu sót của bài báo; em cũng không khẳng định đây là khoảng trống chưa ai nghiên cứu.

Truy nguyên số liệu: docs/paper_mapping.md

## Slide 05 — Mục tiêu nghiên cứu

Thời lượng: 30 giây.

Ý cần giữ: Chốt mục tiêu trước khi trình bày dữ liệu và phương pháp.

Lời nói gợi ý: Đồ án có bốn mục tiêu: xây quy trình tái lập; so sánh đủ chiến lược và kịch bản; đánh giá cả chi phí kỳ vọng lẫn rủi ro đuôi; kiểm tra kết luận khi thay giả định. Đây là chỉ số chi phí và rủi ro, không phải độ chính xác của bài toán phân loại.

Truy nguyên số liệu: docs/assignment_alignment.md; config/scenarios.yaml

## Slide 06 — Dữ liệu UGRansome và biến đại diện mức thiệt hại

Thời lượng: 50 giây.

Ý cần giữ: Dữ liệu có nguồn rõ ràng, nhưng phải giải thích giới hạn đại diện.

Lời nói gợi ý: Tệp em đang dùng có 149.043 dòng và 14 thuộc tính. Kiểm tra dữ liệu không phát hiện ô thiếu hoặc dòng trùng hoàn toàn. UGRansome là bộ dữ liệu dẫn xuất có nhãn dấu hiệu tổng hợp, chiếm khoảng 26,9 phần trăm. Em dùng cột USD làm biến đại diện mức thiệt hại, không xem mỗi dòng là một hồ sơ bồi thường độc lập. Số dòng cũng không đủ để suy ra tần suất sự cố của một tổ chức.

Truy nguyên số liệu: report/data_manifest.json; DATASET_NOTICE.md

Điểm dễ bị hỏi / cần nói chính xác: Ngày tải, phiên bản và giấy phép bản dữ liệu lưu trên máy còn cần xác minh.

## Slide 07 — Lý thuyết mô hình tổn thất tổng hợp

Thời lượng: 40 giây.

Ý cần giữ: Phân biệt tần suất, mức thiệt hại và tổng tổn thất năm; nêu điều kiện hữu hạn của kỳ vọng.

Lời nói gợi ý: Tổn thất năm dùng mô hình Poisson tổng hợp. Số sự cố N có phân phối Poisson; tổn thất L của mỗi sự cố được lấy từ phân phối mức thiệt hại. Các tổn thất và N được giả định độc lập. Tổng tổn thất G bằng không nếu không có sự cố. Kỳ vọng tổng bằng lambda nhân kỳ vọng mức thiệt hại khi kỳ vọng này hữu hạn. Đây là mô hình mở rộng, không phải thuật toán do bài báo lịch sử đề xuất.

Truy nguyên số liệu: src/simulation.py; src/loss_models.py; docs/experimental_protocol.md

## Slide 08 — Lý thuyết tác động của Cyber Control

Thời lượng: 40 giây.

Ý cần giữ: Giải thích tác động bảo vệ và chi phí; tách giả định khỏi bằng chứng dữ liệu.

Lời nói gợi ý: Biện pháp bảo vệ được mô hình hóa qua hai tác động. e_f giảm tham số tần suất; e_s giảm mức thiệt hại của mỗi sự cố. Hai tỷ lệ từ không đến một; không mặc định biện pháp loại hết rủi ro. Chi phí bảo vệ được cộng vào tổng chi phí năm. Khi kết hợp bảo hiểm, phí có thể giảm theo tỷ lệ delta đã cấu hình. Đây là giả định về khuyến khích, không phải quan hệ nhân quả suy ra từ dữ liệu.

Truy nguyên số liệu: src/control.py; config/scenarios.yaml

## Slide 09 — Mô hình Cyber Insurance và tổng chi phí

Thời lượng: 40 giây.

Ý cần giữ: Trình bày rõ ký hiệu, cách áp dụng và giới hạn hợp đồng mô phỏng.

Lời nói gợi ý: Mức khấu trừ áp dụng lên tổng tổn thất năm sau bảo vệ. Bên bảo hiểm trả tỷ lệ q của lớp tổn thất trên mức khấu trừ nhưng không vượt hạn mức M. Khoản chi trả tối đa là q nhân M, không phải M khi q nhỏ hơn một. Tổn thất giữ lại bằng tổn thất trước bảo hiểm trừ khoản chi trả. Tổng chi phí gồm chi phí bảo vệ, phí bảo hiểm sau giảm phí và tổn thất giữ lại. Mô hình chưa biểu diễn đủ điều khoản loại trừ thực tế.

Truy nguyên số liệu: src/insurance.py; src/strategies.py; metadata.json → insurance_basis

## Slide 10 — Quy trình mô phỏng Monte Carlo và tổng chi phí năm

Thời lượng: 55 giây.

Ý cần giữ: Giải thích tổn thất giữ lại và cách áp dụng hợp đồng.

Lời nói gợi ý: Mỗi năm em sinh số sự cố theo Poisson, rồi cộng mức thiệt hại của các sự cố để có tổng tổn thất năm. Biện pháp bảo vệ có hai tác động riêng: giảm tần suất và giảm mức thiệt hại. Bảo hiểm chi trả theo mức khấu trừ, hạn mức và tỷ lệ chia sẻ đã cấu hình. Tổng chi phí gồm chi phí bảo vệ, phí bảo hiểm và tổn thất giữ lại. Hợp đồng áp dụng trên tổng tổn thất cả năm, không phải trên từng sự cố.

Truy nguyên số liệu: metadata.json → insurance_basis; config/scenarios.yaml

Điểm dễ bị hỏi / cần nói chính xác: Lọc Poisson dùng chung tập sự cố tiềm năng để ghép cặp các chiến lược; không thay đổi phân phối biên.

## Slide 11 — Chỉ số đánh giá chi phí và rủi ro

Thời lượng: 45 giây.

Ý cần giữ: Phân biệt VaR với CVaR; phân biệt tổn thất giữ lại với tổng chi phí.

Lời nói gợi ý: Chi phí kỳ vọng được ước lượng bằng trung bình tổng chi phí qua các năm mô phỏng. VaR là ước lượng phân vị, dùng nội suy tuyến tính. CVaR lấy đúng khối lượng phần đuôi trên, có trọng số biên khi cần, thay vì lấy mọi quan sát lớn hơn VaR. Rủi ro còn lại là tỷ số kỳ vọng tổn thất giữ lại trên kỳ vọng tổn thất ban đầu. Khoảng tin cậy Student-t giữa các lần chạy phản ánh nhiễu Monte Carlo có điều kiện, khác với mức phân vị 95% hoặc 99%.

Truy nguyên số liệu: src/metrics.py; seed_aggregation_ci95.csv

## Slide 12 — Chi phí kỳ vọng qua ba kịch bản rủi ro

Thời lượng: 60 giây.

Ý cần giữ: Chỉ lần lượt trục, chú giải, thanh sai số và một so sánh; không đọc toàn bộ hình.

Lời nói gợi ý: Đây là ảnh xuất trực tiếp từ project, dùng Lognormal cơ sở. Trục ngang là bốn chiến lược; màu phân biệt ba kịch bản; trục dọc là USD đại diện mỗi năm. Thanh sai số là CI95 giữa các lần chạy. Ở rủi ro cao, chi phí kỳ vọng Risk Retention khoảng 700,4 nghìn, Control + Insurance khoảng 313,6 nghìn. Không đọc nối các điểm như quan hệ liên tục giữa chiến lược. Slide sau minh họa Gamma, vì vậy cần nói rõ khi đổi phân phối.

Truy nguyên số liệu: figures/expected_cost_ci95.png; seed_aggregation_ci95.csv → lognormal

Điểm dễ bị hỏi / cần nói chính xác: Đơn vị ảnh là USD/năm, không phải nghìn USD. Thứ hạng trung bình chưa chứng minh khác biệt có ý nghĩa thống kê.

## Slide 13 — Chi phí và rủi ro đuôi ở kịch bản rủi ro cao

Thời lượng: 55 giây.

Ý cần giữ: Đọc chú giải màu, rồi so các cột cùng màu giữa bốn chiến lược; hai chỉ số dùng chung đơn vị và thang đo.

Lời nói gợi ý: Ảnh biểu đồ cột ghép dùng Gamma ở kịch bản rủi ro cao, đơn vị nghìn USD đại diện mỗi năm. Trục ngang là bốn chiến lược. Mỗi nhóm có cột xanh biểu diễn chi phí kỳ vọng và cột cam biểu diễn CVaR95; cả hai dùng chung trục dọc bắt đầu từ không. Thanh sai số là CI95 giữa các lần chạy. CVaR95 của Risk Retention khoảng 254,6 nghìn; Control + Insurance là 54,8 nghìn, giảm 78,5 phần trăm. Nhưng chi phí kỳ vọng của kết hợp là 37,2 nghìn, cao hơn Cyber Insurance với 28,8 nghìn. Gamma / cao — E[C] thấp nhất: Cyber Insurance; CVaR95 thấp nhất: Control + Insurance. Cần đọc cả trung bình và rủi ro đuôi thay vì dùng một chỉ số duy nhất.

Truy nguyên số liệu: figures/gamma_high_cost_risk.png; seed_aggregation_ci95.csv → gamma/high

Điểm dễ bị hỏi / cần nói chính xác: CI95 chỉ phản ánh nhiễu Monte Carlo có điều kiện; tỷ lệ giảm không phải hiệu quả nhân quả đã kiểm định.

## Slide 14 — So sánh chi phí giữa ba kịch bản rủi ro

Thời lượng: 45 giây.

Ý cần giữ: Đọc thứ hạng theo chi phí kỳ vọng và liên hệ với mức chấp nhận rủi ro.

Lời nói gợi ý: Bảng này giữ Gamma và thay kịch bản. Chiến lược có chi phí kỳ vọng thấp nhất trong lần chạy này: Thấp: Risk Retention; Vừa: Risk Retention; Cao: Cyber Insurance. Em không diễn giải thứ hạng trung bình thành khuyến nghị cho mọi tổ chức. Tổ chức có mức chấp nhận rủi ro khác vẫn có thể trả nhiều hơn để giảm CVaR.

Truy nguyên số liệu: seed_aggregation_ci95.csv → gamma, expected_cost_mean

Điểm dễ bị hỏi / cần nói chính xác: Thứ hạng theo chi phí kỳ vọng, không phải theo CVaR hay mọi tiêu chí.

## Slide 15 — Rủi ro mô hình và độ nhạy theo phân phối tổn thất

Thời lượng: 60 giây.

Ý cần giữ: Đây là phát hiện phân tích lỗi, không phải số liệu cần che đi.

Lời nói gợi ý: Trung bình USD quan sát khoảng 14,86 nghìn, trong khi kỳ vọng lý thuyết của Lognormal đã ước lượng khoảng 290,71 nghìn, chênh 19,6 lần. Vì vậy em giữ phần chẩn đoán rủi ro mô hình. Gamma có AIC thấp hơn trong các phân phối ứng viên, nhưng AIC chỉ so sánh tương đối trên dữ liệu ước lượng. Chưa có bằng chứng Gamma mô tả đúng tổn thất cực đoan ngoài mẫu. Chọn phân phối cũng có thể làm đổi chiến lược có chi phí kỳ vọng thấp nhất.

Truy nguyên số liệu: distribution_diagnostics.csv; metadata.json → candidate_fits

Điểm dễ bị hỏi / cần nói chính xác: Không dùng AIC để tuyên bố Gamma đúng thực tế. Pareto ước lượng có tham số dạng < 1 nên kỳ vọng lý thuyết không hữu hạn.

## Slide 16 — Phân tích độ nhạy của các tham số mô hình

Thời lượng: 50 giây.

Ý cần giữ: Đọc trục, hệ số gốc và đường nhạy nhất; giữ điều kiện Lognormal, rủi ro cao, Control + Insurance.

Lời nói gợi ý: Đây là ảnh độ nhạy từ project. Em giảm hoặc tăng từng tham số 50%, giữ các phần còn lại. Hệ số một là cấu hình gốc. Trục dọc là CVaR95 tuyệt đối, không phải phần trăm thay đổi. Đường đi lên nghĩa là rủi ro đuôi tăng; đường đi xuống nghĩa là giảm. Độ dốc lớn cho thấy kết quả nhạy hơn với tham số đó. Các đường thể hiện những thí nghiệm thay từng tham số, không phải thay tất cả đồng thời.

Truy nguyên số liệu: figures/sensitivity_parameters.png; sensitivity_runs.csv; metadata.json → random_protocol

Điểm dễ bị hỏi / cần nói chính xác: Đây là biến động trong mô hình với luồng ngẫu nhiên được kiểm soát, không phải hiệu quả thực địa.

## Slide 17 — Phân tích loại bỏ thành phần bảo vệ

Thời lượng: 45 giây.

Ý cần giữ: Chọn đúng màu kịch bản cao rồi so cột đầy đủ với cột bỏ giảm mức thiệt hại.

Lời nói gợi ý: Hình từ project giữ đủ ba kịch bản, mỗi nhóm cột là một biến thể. Ở rủi ro cao, bỏ tác động giảm mức thiệt hại làm CVaR95 thay đổi khoảng 69,0 phần trăm so với mô hình đầy đủ. Khi bỏ một tác động bảo vệ, chi phí bảo vệ giữ nguyên; khi bỏ bảo hiểm thì bỏ cả phí bảo hiểm. Đây là can thiệp trong mô hình, chưa chứng minh hiệu quả thực tế.

Truy nguyên số liệu: figures/ablation.png; ablation_runs.csv → high, mean across seeds

Điểm dễ bị hỏi / cần nói chính xác: Hình thể hiện CVaR95; chi phí kỳ vọng từng biến thể vẫn lưu trong CSV, không được suy từ chiều cao cột.

## Slide 18 — Tối ưu hóa phân bổ nguồn lực dưới ràng buộc ngân sách

Thời lượng: 60 giây.

Ý cần giữ: Nêu hàm mục tiêu, ngân sách, tách lần chạy chọn/đánh giá và khoảng tin cậy.

Lời nói gợi ý: Em duyệt lưới mức đầu tư bảo vệ và hệ số hạn mức, chỉ giữ phương án có chi phí cố định không quá 35.000 USD đại diện. Hàm mục tiêu kết hợp chi phí kỳ vọng và CVaR với trọng số 0,10. Chọn trên các giá trị khởi tạo [42, 123, 2026], rồi đánh giá lại bằng [10042, 10123, 12026]. Đây là kết quả trong lưới thử theo giả định hiện tại, chưa phải quyết định tối ưu ổn định cho doanh nghiệp thật.

Truy nguyên số liệu: optimization_best.csv; metadata.json → optimization

Điểm dễ bị hỏi / cần nói chính xác: Phí bảo hiểm tỷ lệ với hạn mức là giả định tuyến tính. Ngân sách không phải trần tổng chi phí cả năm.

## Slide 19 — Kiểm chứng tính đúng đắn và khả năng tái lập

Thời lượng: 40 giây.

Ý cần giữ: Thời gian là phép đo trên máy hiện tại, không hứa hẹn tốc độ chung.

Lời nói gợi ý: Lần chạy này có 98 kiểm thử đạt. Các bước tính toán và xuất báo cáo mất khoảng 105,29 giây, chưa gồm tạo slide và ZIP; thực nghiệm chính khoảng 18,77 giây, đã gồm lưu mẫu. Có kiểm tra khoản chi trả, tổn thất giữ lại, ngân sách và CVaR khi nhiều giá trị bằng không. Cấu hình và mẫu mô phỏng được lưu để truy nguyên từng con số.

Truy nguyên số liệu: pipeline_log.json; metadata.json; tests/

Điểm dễ bị hỏi / cần nói chính xác: Số kiểm thử và thời gian lấy từ nhật ký của đúng lần chạy.

## Slide 20 — Diễn giải kết quả và ý nghĩa ra quyết định

Thời lượng: 40 giây.

Ý cần giữ: Giải thích điều kết quả cho phép nói và điều chưa cho phép nói.

Lời nói gợi ý: Kết quả thể hiện sự đánh đổi giữa chi phí và rủi ro. Gamma / cao — E[C] thấp nhất: Cyber Insurance; CVaR95 thấp nhất: Control + Insurance. Khi đổi phân phối, quy mô tổn thất và lựa chọn có thể đổi. Khung này giúp nhìn rõ điều kiện đằng sau quyết định, không cung cấp một khuyến nghị cố định cho mọi doanh nghiệp.

Truy nguyên số liệu: seed_aggregation_ci95.csv; convergence_summary.csv

## Slide 21 — Giới hạn dữ liệu, mô hình và khả năng áp dụng

Thời lượng: 40 giây.

Ý cần giữ: Nói giới hạn cụ thể, gắn với tác động lên kết luận.

Lời nói gợi ý: Có năm giới hạn ảnh hưởng trực tiếp đến kết luận. Dữ liệu chưa phải hồ sơ bồi thường độc lập; tần suất còn là giả định; biện pháp bảo vệ và hợp đồng chưa được hiệu chỉnh thực địa. Poisson bỏ qua tương quan và sự cố hệ thống. Khoảng tin cậy giữa các lần chạy chưa bao gồm bất định của ước lượng tham số và dữ liệu nguồn. Đây là khung thí nghiệm để kiểm chứng, so sánh giả định, chưa phải công cụ báo giá bảo hiểm.

Truy nguyên số liệu: docs/paper_mapping.md; DATASET_NOTICE.md

## Slide 22 — Kết luận và định hướng phát triển

Thời lượng: 35 giây.

Ý cần giữ: Kết thúc bằng kết luận dựa trên kết quả, không bằng khẩu hiệu.

Lời nói gợi ý: Em rút ra ba điểm. Thứ nhất, chi phí kỳ vọng thấp nhất chưa chắc có rủi ro đuôi thấp nhất. Thứ hai, phân phối tổn thất làm đổi quy mô chi phí và lựa chọn chiến lược. Thứ ba, tối ưu hóa cần công khai ngân sách, giả định và độ ổn định. Phân tích hội tụ còn cho thấy đuôi Lognormal chưa ổn định qua các cỡ mẫu. Bước tiếp theo là tăng số lần chạy, nghiên cứu bất định tham số và bổ sung dữ liệu phù hợp hơn.

Truy nguyên số liệu: seed_aggregation_ci95.csv; optimization_best.csv; convergence_summary.csv

## Slide 23 — Tài liệu tham khảo

Thời lượng: 20 giây.

Ý cần giữ: Chỉ liệt kê nguồn gắn với đề tài DT144.

Lời nói gợi ý: Nguồn đã dùng gồm bài báo nền, nghiên cứu và bộ dữ liệu UGRansome, cùng đề DT144. Em phân biệt nguồn nghiên cứu với dữ liệu thực nghiệm và lưu mã kiểm tra cho bản dữ liệu trên máy. Thông tin chưa kiểm chứng được ghi rõ là chưa xác minh.

Truy nguyên số liệu: docs/paper_mapping.md; DATASET_NOTICE.md

## Slide 24 — Cảm ơn

Thời lượng: 10 giây.

Ý cần giữ: Dừng để nhận câu hỏi; chỉ mở phụ lục khi cần.

Lời nói gợi ý: Em xin kết thúc phần trình bày. Em cảm ơn thầy cô đã lắng nghe và mong nhận được góp ý về dữ liệu, giả định và thiết kế thực nghiệm.

Truy nguyên số liệu: Không có số liệu mới

## Slide 25 — Bảng tra nhanh số liệu ở kịch bản rủi ro cao

Phụ lục: không tính vào thời lượng chính.

Ý cần giữ: Dùng để đối chiếu, không đọc toàn bảng trong phần chính.

Lời nói gợi ý: Chỉ mở phụ lục khi cần đối chiếu con số cụ thể. Nói rõ mô hình, kịch bản rủi ro cao, chỉ số và đơn vị. E[C], CI, VaR95 và CVaR95 tính theo nghìn USD đại diện; rủi ro còn lại tính theo phần trăm. Cột ± CI95 là nửa độ rộng khoảng tin cậy Student-t quanh chi phí kỳ vọng. Rủi ro còn lại là kỳ vọng tổn thất giữ lại chia kỳ vọng tổn thất ban đầu trong cùng mô hình và kịch bản.

Truy nguyên số liệu: seed_aggregation_ci95.csv

## Slide 26 — Ma trận thí nghiệm được giữ cố định trước khi so sánh

Phụ lục: không tính vào thời lượng chính.

Ý cần giữ: 72 tổ hợp không phải 72 tổ chức thật; đây là kích thước ma trận mô phỏng.

Lời nói gợi ý: Ma trận chính có 72 tổ hợp. Mỗi tổ hợp gồm 20.000 năm mô phỏng, tổng cộng 1,44 triệu năm. Các giá trị khởi tạo ngẫu nhiên được dùng cho tất cả kịch bản và chiến lược. Lognormal là mô hình cơ sở theo cấu hình; Gamma là biến thể có AIC thấp hơn. Em lưu mẫu mô phỏng và chỉ số theo từng tổ hợp để kiểm tra lại, không chỉ giữ trung bình cuối cùng.

Truy nguyên số liệu: metadata.json; experiment_results.csv

## Slide 27 — So sánh ghép cặp và khoảng tin cậy của chênh lệch chi phí

Phụ lục: không tính vào thời lượng chính.

Ý cần giữ: Đọc dấu, khoảng tin cậy và phạm vi của kết luận.

Lời nói gợi ý: Em tính chênh lệch chi phí trong từng cặp lần chạy trước, rồi tính trung bình và khoảng tin cậy giữa các cặp. Cách này phù hợp khi các chiến lược dùng chung sự cố mô phỏng. Dấu âm nghĩa là rẻ hơn tự giữ. Khoảng tin cậy chỉ phản ánh bất định Monte Carlo có điều kiện, chưa bao gồm bất định dữ liệu và chưa hiệu chỉnh nhiều phép so sánh.

Truy nguyên số liệu: paired_comparisons_ci95.csv → gamma/high/expected_cost

## Slide 28 — Phân tích hội tụ theo số năm mô phỏng

Phụ lục: không tính vào thời lượng chính.

Ý cần giữ: Không tuyên bố hội tụ chỉ vì tăng n; đọc đúng hai thang dọc riêng.

Lời nói gợi ý: Em khai báo trước ba cỡ mẫu và chạy đủ các cấu hình. Hình rút riêng Control + Insurance ở rủi ro cao, hai ô là Gamma và Lognormal với thang dọc riêng. Trục ngang dùng thang logarit. Cần đọc cả CVaR và thanh sai số, không so chiều cao hai ô như cùng một thang. Các cỡ mẫu dùng lại giá trị khởi tạo không phải các lần chạy độc lập để gộp khoảng tin cậy. Khoảng rộng hoặc trung bình biến động cho thấy bằng chứng hội tụ còn hạn chế.

Truy nguyên số liệu: figures/convergence.png; convergence_runs.csv; convergence_summary.csv

## Slide 29 — Trình diễn bằng dòng lệnh — không cần trang web

Phụ lục: không tính vào thời lượng chính.

Ý cần giữ: Mở sẵn cửa sổ dòng lệnh và report/Ket_qua_terminal.txt trước buổi bảo vệ.

Lời nói gợi ý: Em chạy run_demo.bat để hiện dữ liệu và kết quả bằng dòng lệnh. Mục A có nguồn và mã kiểm tra; C có chi phí, VaR, CVaR và từng lần chạy; E có độ nhạy, loại bỏ thành phần và tối ưu hóa. Em đổi sang kịch bản thấp, rồi sang Lognormal để thấy kết luận thay đổi. Không mở trang web hoặc tải dữ liệu lên mạng. Nếu thiếu thời gian, dùng bản xuất đã lưu thay vì chạy lại toàn bộ quy trình.

Truy nguyên số liệu: README.md; results/latest.json

## Câu hỏi phản biện

Hỏi: Vì sao không dùng học máy?

Trả lời gợi ý: Đề yêu cầu so sánh quyết định quản trị rủi ro. Mô phỏng Monte Carlo và phân tích quyết định giải quyết trực tiếp mục tiêu này. Không có nhiệm vụ phân loại nên độ chính xác không phải chỉ số chính.

Hỏi: Đã tái lập được gì từ bài báo?

Trả lời gợi ý: Vận dụng có chọn lọc bốn thách thức: phạm vi bảo hiểm, khả năng thanh toán, thu thập dữ liệu và cơ chế khuyến khích. Bài báo là nghiên cứu lịch sử; mô hình định lượng là phần mở rộng của đồ án.

Hỏi: Dữ liệu có thật không?

Trả lời gợi ý: Tệp nguồn lấy từ Kaggle. UGRansome là dữ liệu dẫn xuất có dấu hiệu tổng hợp; USD chỉ là biến đại diện. Không khẳng định mỗi dòng là hồ sơ bồi thường độc lập. Mẫu Monte Carlo là dữ liệu mô phỏng.

Hỏi: Lấy lambda ở đâu?

Trả lời gợi ý: Lambda cơ sở 0.9 là giả định trong cấu hình, không suy ra từ số bản ghi. Dữ liệu thiếu số tổ chức và thời gian được theo dõi để tính tần suất; vì vậy cần phân tích độ nhạy tần suất.

## Câu hỏi phản biện

Hỏi: Vì sao Lognormal cho số lớn hơn Gamma?

Trả lời gợi ý: Lognormal có sigma ước lượng khoảng 3,19. Kỳ vọng lý thuyết exp(mu + sigma²/2) nhạy với sigma, có thể cao hơn trung bình mẫu. Đây là rủi ro mô hình, được công bố bằng chẩn đoán và so sánh phân phối.

Hỏi: Gamma có AIC thấp hơn thì chắc chắn đúng hơn không?

Trả lời gợi ý: Không. AIC chỉ so sánh tương đối trên mẫu ước lượng. Cần kiểm tra ngoài mẫu, độ phù hợp phần đuôi và bất định tham số trước khi dự báo thực tế.

Hỏi: Vì sao khoảng tin cậy Lognormal rộng?

Trả lời gợi ý: Các tổn thất cực đoan hiếm gặp làm ước lượng biến động. Tăng cỡ mẫu mỗi lần chưa thay thế việc tăng số lần chạy và phân tích bất định tham số. Chưa thể khẳng định phương án ổn định.

Hỏi: Vì sao phải kiểm soát giá trị khởi tạo ngẫu nhiên?

Trả lời gợi ý: Cùng giá trị khởi tạo chưa đủ nếu đổi lambda làm lệch thứ tự lấy mẫu tổn thất. Lọc Poisson dùng chung ngưỡng bao tần suất và luồng lấy mẫu; giảm lambda giữ tập con sự cố. Cách này giảm nhiễu so sánh, không sửa số bằng tay và không thay thế kiểm chứng ngoài mẫu.

## Câu hỏi phản biện

Hỏi: CVaR khác VaR thế nào?

Trả lời gợi ý: VaR là ngưỡng phân vị. CVaR là bình quân đúng phần đuôi trên theo khối lượng xác suất. Với 99 số 0 và một tổn thất 100, CVaR95 bằng 20. Kiểm thử hồi quy bao phủ giá trị bằng không, giá trị trùng và trọng số biên.

Hỏi: Vì sao rủi ro còn lại khác chi phí kỳ vọng?

Trả lời gợi ý: Rủi ro còn lại dùng tổn thất giữ lại chia tổn thất ban đầu. Tổng chi phí còn cộng phí bảo hiểm và chi phí bảo vệ. Do đó giảm rủi ro còn lại chưa chắc giảm tổng chi phí.

Hỏi: Hạn mức có phải khoản chi trả tối đa không?

Trả lời gợi ý: Hạn mức áp dụng trước tỷ lệ chi trả. Với hạn mức 250.000 và tỷ lệ 90%, khoản trả tối đa là 225.000 USD đại diện. Hợp đồng theo tổng tổn thất năm, không theo từng sự cố.

Hỏi: Tối ưu hóa có tìm được nghiệm tối ưu toàn cục không?

Trả lời gợi ý: Không. Đây là phương án có hàm mục tiêu thấp nhất trong lưới đã cấu hình, thỏa ngân sách chi phí cố định. Quan hệ giữa giá và mức bảo vệ/hạn mức là giả định phải công khai.

## Câu hỏi phản biện

Hỏi: Vì sao tách lần chạy lựa chọn và đánh giá?

Trả lời gợi ý: Để không báo lại chính nhiễu đã dùng chọn phương án. Các giá trị khởi tạo đánh giá khác nhóm lựa chọn giúp kiểm tra lại, nhưng chưa thay thế kiểm chứng bằng dữ liệu độc lập.

Hỏi: Kiểm thử đạt có chứng minh mô hình đúng thực tế không?

Trả lời gợi ý: Kiểm thử xác nhận cách tính và các bất biến toán học/tài chính, không chứng minh giả định phản ánh doanh nghiệp thật. Khả năng áp dụng thực tế vẫn là giới hạn.

Hỏi: Đóng góp riêng là gì?

Trả lời gợi ý: Chuyển khung khái niệm thành phép đo; lưu nguồn, mẫu và cấu hình; kiểm tra CVaR khi có giá trị trùng; so sánh hai phân phối; phân tích độ nhạy, loại bỏ thành phần và tối ưu với lần chạy đánh giá riêng.

Hỏi: Nếu có thêm thời gian sẽ làm gì?

Trả lời gợi ý: Ưu tiên dữ liệu sự cố/bồi thường có mức phơi nhiễm rõ ràng; đánh giá phần đuôi và bất định tham số bằng lấy mẫu lại; kiểm tra hội tụ qua nhiều lần chạy; sau đó mô hình tương quan và hợp đồng theo từng sự cố.

## Tập dượt và demo

Nếu có 8 phút: tóm tắt giới thiệu/mục tiêu (2–5); nêu định nghĩa và công thức cốt lõi (6–11), hai kết quả chính (12–15), tóm tắt mở rộng (16–18) rồi kết luận (22). Không đọc toàn bộ bảng.

Bản đầy đủ khoảng 17 phút. Nếu có 15 phút, rút ngắn giới thiệu và nêu một kết quả chính mỗi phân tích; giữ lý thuyết, giả định và rủi ro mô hình. Năm phụ lục chỉ mở khi cần.

Trình diễn: .\run_demo.bat --run "results/runs/20261208T012720Z_3aa84e7e" --section A để kiểm tra nguồn; đổi A thành C để đọc kết quả hoặc E để xem mở rộng. Giữ nguyên --run. Thêm --scenario high --distribution lognormal để chỉ rủi ro mô hình; --scenario low --distribution gamma để đổi kịch bản.

Nếu cửa sổ dòng lệnh lỗi: dùng report/Ket_qua_terminal.txt, PDF và phụ lục. Không chỉnh số tay để khớp lời nói.

Không nói: “dữ liệu hoàn toàn thực”, “tốt hơn bài báo”, “Gamma chắc chắn đúng”, “đã tìm tối ưu toàn cục”, hoặc “khoảng tin cậy phản ánh toàn bộ bất định thực tế”.

Trước khi nộp: xác minh giấy phép, phiên bản và ngày tải dữ liệu; bổ sung thông tin nhóm; mở thử PowerPoint/máy chiếu. Nếu chạy lại quy trình, phải dùng slide và tài liệu của cùng mã lần chạy mới.
