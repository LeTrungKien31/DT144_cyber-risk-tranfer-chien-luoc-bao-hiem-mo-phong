# Hướng dẫn thuyết trình DT144

Run: `20261207T215928Z_8ebbb2f7`

21 slide chính + 5 phụ lục · khoảng 14,8 phút. Lời thoại dùng để tập, không đọc nguyên văn.

## Slide 01 — Trang mở đầu

Thời lượng: 30 giây.

Ý cần giữ: Nêu được bài toán ra quyết định trước khi nói về công cụ.

Lời nói gợi ý: Em nghiên cứu một quyết định khá cụ thể: với cùng một rủi ro mạng, tổ chức nên tự chịu tổn thất, đầu tư control hay mua bảo hiểm? Em so sánh bốn chiến lược trong ba kịch bản bằng mô phỏng. Mục tiêu là nhìn đồng thời chi phí bình quân và phần rủi ro tổ chức vẫn phải giữ lại.

Truy nguyên số liệu: metadata.json → config

## Slide 02 — Chi phí thấp chưa chắc đã chịu được tổn thất lớn

Thời lượng: 40 giây.

Ý cần giữ: Expected cost và khả năng chịu tail risk là hai góc nhìn khác nhau.

Lời nói gợi ý: Nếu chỉ nhìn chi phí trung bình, tự giữ có thể là lựa chọn rẻ. Nhưng khi tổn thất lớn xuất hiện, tổ chức có thể không chịu được phần đuôi rủi ro đó. Vì vậy em không dùng một metric duy nhất. Em so sánh expected cost với VaR, CVaR và residual risk, sau đó xem lựa chọn có thay đổi giữa các kịch bản hay không.

Truy nguyên số liệu: docs/assignment_alignment.md

## Slide 03 — Từ khung phân tích của bài báo đến mô hình thực nghiệm

Thời lượng: 45 giây.

Ý cần giữ: Phân biệt đóng góp từ paper và đóng góp định lượng của đồ án.

Lời nói gợi ý: Bài báo nền không đưa ra một thuật toán Monte Carlo để sao chép. Tác giả phân tích lịch sử các cơ chế chuyển giao rủi ro qua bốn thách thức này. Em tái lập có chọn lọc cách tổ chức vấn đề, rồi chuyển thành các đại lượng có thể tính. Chẳng hạn coverage được thể hiện qua payout và khoảng trống bảo hiểm. Phần solvency chỉ được đo gián tiếp bằng tail payout, chưa phải mô hình vốn đầy đủ của insurer.

Truy nguyên số liệu: docs/paper_mapping.md

Điểm dễ bị hỏi / cần nói chính xác: Không nói đã tái tạo chính xác kết quả số của paper.

## Slide 04 — Khoảng trống cần giải quyết trong phạm vi đồ án

Thời lượng: 35 giây.

Ý cần giữ: Nêu khoảng trống của sản phẩm thực nghiệm DT144, không phóng đại novelty.

Lời nói gợi ý: Bài báo cho em một khung nhìn lịch sử về risk transfer. Trong phạm vi đồ án, phần cần bổ sung là chuyển khung đó thành một thí nghiệm định lượng, có so sánh công bằng và lưu đủ bằng chứng. Em không coi việc paper không chạy Monte Carlo là một thiếu sót của paper, cũng không khẳng định đây là khoảng trống chưa ai nghiên cứu.

Truy nguyên số liệu: docs/paper_mapping.md

## Slide 05 — Mục tiêu nghiên cứu

Thời lượng: 30 giây.

Ý cần giữ: Chốt mục tiêu trước khi trình bày dữ liệu và phương pháp.

Lời nói gợi ý: Đồ án có bốn mục tiêu: xây một pipeline chạy lại được; so sánh đủ chiến lược và scenario; đánh giá cả mean lẫn tail risk; và kiểm tra kết luận khi thay giả định. Các chỉ số là chi phí và rủi ro, không phải Accuracy của một bài toán phân loại.

Truy nguyên số liệu: docs/assignment_alignment.md; config/scenarios.yaml

## Slide 06 — 149.043 dòng dữ liệu — chưa phải hồ sơ bồi thường

Thời lượng: 50 giây.

Ý cần giữ: Dữ liệu có nguồn rõ ràng, nhưng phải giải thích giới hạn đại diện.

Lời nói gợi ý: File em đang dùng có 149.043 dòng và 14 thuộc tính. Validation không phát hiện ô thiếu hoặc dòng trùng hoàn toàn. Tuy nhiên, cần nói rõ đây là UGRansome, một dataset dẫn xuất có cả nhãn synthetic signature, chiếm khoảng 26,9 phần trăm. Vì vậy em dùng cột USD làm proxy cho mức độ thiệt hại, không xem mỗi dòng là một hồ sơ bồi thường độc lập. Em cũng không suy ra tần suất sự cố một tổ chức từ số dòng của dataset.

Truy nguyên số liệu: report/data_manifest.json; DATASET_NOTICE.md

Điểm dễ bị hỏi / cần nói chính xác: Ngày tải, version và license snapshot còn cần xác minh.

## Slide 07 — Một năm mô phỏng tạo ra chi phí như thế nào?

Thời lượng: 55 giây.

Ý cần giữ: Giải thích được retained loss và policy basis.

Lời nói gợi ý: Mỗi năm em sinh số incident theo Poisson, rồi cộng severity của các incident để có annual loss. Control có hai hiệu ứng riêng: giảm tần suất và giảm mức thiệt hại. Sau đó insurance chi trả theo deductible, layer limit và coinsurance. Chi phí của tổ chức là chi phí control, cộng premium, cộng phần loss còn lại. Một điểm dễ nhầm là policy này áp dụng trên tổng loss cả năm, không phải một hợp đồng per-incident.

Truy nguyên số liệu: metadata.json → insurance_basis; config/scenarios.yaml

Điểm dễ bị hỏi / cần nói chính xác: Poisson thinning dùng chung tập sự cố tiềm năng để ghép cặp các chiến lược; không thay đổi phân phối biên.

## Slide 08 — Đọc kết quả qua bốn chỉ số

Thời lượng: 45 giây.

Ý cần giữ: Phân biệt VaR với CVaR; phân biệt residual loss với total cost.

Lời nói gợi ý: Expected cost trả lời mỗi năm trung bình tổ chức tốn bao nhiêu. VaR95 là ngưỡng phân vị; CVaR95 nhìn sâu hơn vào trung bình của năm phần trăm trường hợp xấu nhất. Residual risk chỉ tính cyber loss còn giữ lại, không cộng premium hay chi phí control. Các thanh sai số sau đây là Student-t CI giữa 3 seed, nên phản ánh noise của Monte Carlo khi đã cố định mô hình, chưa phản ánh toàn bộ bất định dữ liệu.

Truy nguyên số liệu: src/metrics.py; seed_aggregation_ci95.csv

## Slide 09 — Cùng rủi ro cao, phân phối khác cho chi phí khác

Thời lượng: 60 giây.

Ý cần giữ: Nêu giá trị và đơn vị; chỉ rõ mỗi panel có thang đo riêng.

Lời nói gợi ý: Ở đây em giữ nguyên high scenario. Với Lognormal, expected cost tự giữ khoảng 700,4 nghìn USD proxy, còn kết hợp khoảng 313,6 nghìn. Với Gamma, insurance có expected cost khoảng 28,8 nghìn. Hai panel dùng thang đo riêng, cùng đơn vị nghìn USD proxy. Lựa chọn distribution có thể làm đổi cả quy mô thiệt hại và thứ hạng chiến lược.

Truy nguyên số liệu: seed_aggregation_ci95.csv → high, expected_cost_mean/ci95

Điểm dễ bị hỏi / cần nói chính xác: CI Lognormal rất rộng. Không kết luận một chiến lược vượt trội có ý nghĩa thống kê từ thứ hạng mean.

## Slide 10 — Chi phí và rủi ro đuôi ở kịch bản rủi ro cao

Thời lượng: 55 giây.

Ý cần giữ: Nhấn điều kiện Gamma/high và nêu cả lợi ích lẫn chi phí.

Lời nói gợi ý: Nếu cố định Gamma và high scenario, CVaR95 của tự giữ khoảng 254,6 nghìn USD proxy; kết hợp là 54,8 nghìn. Expected cost của kết hợp là 37,2 nghìn; insurance riêng là 28,8 nghìn. Gamma / cao — E[C] thấp nhất: Bảo hiểm; CVaR95 thấp nhất: Kết hợp. Cần đọc cả mean và phần đuôi thay vì dùng một metric duy nhất.

Truy nguyên số liệu: seed_aggregation_ci95.csv → gamma/high

Điểm dễ bị hỏi / cần nói chính xác: Tỷ lệ giảm là mô tả mean mô phỏng, không phải hiệu quả nhân quả đã kiểm định.

## Slide 11 — So sánh chi phí giữa ba kịch bản rủi ro

Thời lượng: 45 giây.

Ý cần giữ: Đọc thứ hạng theo expected cost và liên hệ với risk appetite.

Lời nói gợi ý: Bảng này giữ Gamma và thay scenario. Chiến lược có expected cost thấp nhất theo run này: Thấp: Tự giữ; Vừa: Tự giữ; Cao: Bảo hiểm. Em không diễn giải thứ hạng mean thành khuyến nghị áp dụng cho mọi tổ chức. Một tổ chức có risk appetite khác vẫn có thể chấp nhận trả nhiều hơn để giảm CVaR.

Truy nguyên số liệu: seed_aggregation_ci95.csv → gamma, expected_cost_mean

Điểm dễ bị hỏi / cần nói chính xác: Thứ hạng là theo expected cost, không phải theo CVaR hay mọi tiêu chí.

## Slide 12 — Đổi phân phối, lựa chọn cũng có thể đổi

Thời lượng: 60 giây.

Ý cần giữ: Đây là phát hiện phân tích lỗi, không phải số liệu cần che đi.

Lời nói gợi ý: Mean USD quan sát là khoảng 14,86 nghìn, trong khi mean lý thuyết của Lognormal fit khoảng 290,71 nghìn, chênh 19,6 lần. Đây là lý do em giữ phần chẩn đoán model risk. Gamma có AIC thấp hơn trong tập candidates, nhưng AIC chỉ đánh giá tương đối trên dữ liệu fit. Em chưa có bằng chứng rằng Gamma mô tả đúng phần extreme tail ngoài mẫu. Bảng dưới cho thấy chọn model còn làm đổi chiến lược có mean thấp nhất.

Truy nguyên số liệu: distribution_diagnostics.csv; metadata.json → candidate_fits

Điểm dễ bị hỏi / cần nói chính xác: Không dùng AIC để tuyên bố Gamma chính xác ngoài thực tế. Pareto fit có shape < 1 nên mean lý thuyết không hữu hạn.

## Slide 13 — Giả định nào ảnh hưởng nhiều đến kết quả?

Thời lượng: 50 giây.

Ý cần giữ: Giải thích kiểm soát random stream, không diễn giải như hiệu quả thực địa.

Lời nói gợi ý: Em thử tăng hoặc giảm từng giả định 50%, những phần khác giữ nguyên. Mốc giữa là CVaR của cấu hình gốc. Thanh sang phải nghĩa là chi phí trong các năm xấu tăng; sang trái nghĩa là giảm. Thanh càng dài thì kết quả càng nhạy với giả định đó. Đây là lý do không nên xem một cấu hình duy nhất là câu trả lời cho mọi tổ chức. Các sự cố mô phỏng được ghép cặp để hạn chế nhiễu khi so sánh.

Truy nguyên số liệu: sensitivity_runs.csv; metadata.json → random_protocol

Điểm dễ bị hỏi / cần nói chính xác: Tính lồng nhau chỉ áp dụng trong cùng model, seed, n và envelope; không phải sửa số liệu để đường cong đẹp.

## Slide 14 — Bỏ từng lớp bảo vệ thì điều gì thay đổi?

Thời lượng: 45 giây.

Ý cần giữ: Phân biệt ablation với sensitivity và nói rõ thành phần được giữ cố định.

Lời nói gợi ý: Ablation tách đóng góp từng thành phần trong mô hình. So với full model, bỏ severity effect làm CVaR95 thay đổi khoảng 69,0 phần trăm. Bảng cũng giữ kết quả bỏ frequency effect và insurance để đối chiếu. Khi bỏ một effect, control cost giữ nguyên; khi bỏ insurance thì bỏ cả premium. Đây là can thiệp trong mô hình, chưa phải hiệu quả thực tế của control.

Truy nguyên số liệu: ablation_runs.csv → high, mean across seeds

Điểm dễ bị hỏi / cần nói chính xác: Không so mô hình thiếu insurance nhưng vẫn tính premium; implementation đã bỏ cả hai.

## Slide 15 — Ngân sách 35 nghìn USD: lựa chọn sau tối ưu

Thời lượng: 60 giây.

Ý cần giữ: Nêu objective, budget, selection/evaluation split và CI.

Lời nói gợi ý: Em duyệt grid intensity và coverage multiplier, chỉ giữ phương án có fixed cost không quá 35.000 USD proxy. Objective kết hợp expected cost và CVaR với risk weight 0,10. Chọn trên seeds [42, 123, 2026], rồi đánh giá trên [10042, 10123, 12026]. Bảng là kết quả đánh giá lại. Đây chỉ là lựa chọn trong grid và theo giả định hiện tại, chưa phải quyết định tối ưu ổn định cho doanh nghiệp thật.

Truy nguyên số liệu: optimization_best.csv; metadata.json → optimization

Điểm dễ bị hỏi / cần nói chính xác: Premium scale theo coverage là giả định tuyến tính. Không diễn giải budget thành tổng chi phí tối đa cả năm.

## Slide 16 — Chạy được trong terminal, kiểm tra được từng con số

Thời lượng: 40 giây.

Ý cần giữ: Đọc runtime như phép đo trên máy hiện tại, không hứa hẹn tốc độ chung.

Lời nói gợi ý: Run này có 82 tests pass. Các bước tính toán và xuất báo cáo mất khoảng 101,40 giây, chưa gồm thời gian tạo slide và ZIP; riêng main experiment khoảng 18,80 giây và đã gồm việc lưu samples. Có kiểm tra payout, retained loss, budget và CVaR khi nhiều giá trị bằng không. Em lưu config và samples để truy nguyên được mỗi con số trong slide.

Truy nguyên số liệu: pipeline_log.json; metadata.json; tests/

Điểm dễ bị hỏi / cần nói chính xác: Số tests và runtime là số đã lưu của run, không khẳng định vừa chạy lại trong task chỉnh slide.

## Slide 17 — Diễn giải kết quả và ý nghĩa ra quyết định

Thời lượng: 40 giây.

Ý cần giữ: Giải thích điều kết quả cho phép nói và điều chưa cho phép nói.

Lời nói gợi ý: Kết quả nên được đọc như một trade-off. Gamma / cao — E[C] thấp nhất: Bảo hiểm; CVaR95 thấp nhất: Kết hợp. Khi đổi phân phối, quy mô loss và lựa chọn có thể đổi. Giá trị của khung này là giúp nhìn rõ điều kiện đằng sau một quyết định, không phải cung cấp một khuyến nghị cố định cho mọi doanh nghiệp.

Truy nguyên số liệu: seed_aggregation_ci95.csv; convergence_summary.csv

## Slide 18 — Kết quả này chưa thay thế đánh giá thực tế

Thời lượng: 40 giây.

Ý cần giữ: Nói giới hạn cụ thể, gắn với tác động lên kết luận.

Lời nói gợi ý: Có năm giới hạn ảnh hưởng trực tiếp đến cách đọc kết quả. Dữ liệu chưa phải claims độc lập; frequency còn giả định; control và policy chưa được hiệu chỉnh thực địa. Poisson cũng bỏ qua tương quan và sự cố hệ thống. Cuối cùng, CI qua seed chưa bao gồm uncertainty của fit và dữ liệu nguồn. Vì vậy phần hợp lý nhất của đồ án hiện tại là một khung thí nghiệm có thể kiểm chứng và so sánh giả định, chưa phải công cụ báo giá bảo hiểm.

Truy nguyên số liệu: docs/paper_mapping.md; DATASET_NOTICE.md

## Slide 19 — Không có một lựa chọn tốt nhất cho mọi tình huống

Thời lượng: 35 giây.

Ý cần giữ: Kết thúc bằng kết luận dựa trên kết quả, không bằng khẩu hiệu.

Lời nói gợi ý: Em rút ra ba điểm. Thứ nhất, mean thấp nhất chưa chắc có tail risk thấp nhất. Thứ hai, loss distribution làm đổi quy mô chi phí và lựa chọn chiến lược. Thứ ba, optimization cần công khai budget, giả định và độ ổn định. Convergence study còn cho thấy tail Lognormal chưa ổn định qua các kích thước mẫu. Bước tiếp theo là tăng số seed, nghiên cứu uncertainty của fit và dữ liệu phù hợp hơn.

Truy nguyên số liệu: seed_aggregation_ci95.csv; optimization_best.csv; convergence_summary.csv

## Slide 20 — Tài liệu tham khảo

Thời lượng: 20 giây.

Ý cần giữ: Chỉ liệt kê nguồn gắn với đề tài DT144.

Lời nói gợi ý: Đây là các nguồn thực sự được dùng: paper nền, nghiên cứu và dataset UGRansome, cùng đề DT144. Em phân biệt nguồn nghiên cứu với dữ liệu chạy và lưu checksum cho snapshot. Những thông tin tải dữ liệu chưa kiểm chứng vẫn để rõ là chưa xác minh.

Truy nguyên số liệu: docs/paper_mapping.md; DATASET_NOTICE.md

## Slide 21 — Cảm ơn

Thời lượng: 10 giây.

Ý cần giữ: Dừng để nhận câu hỏi; chỉ mở phụ lục khi cần.

Lời nói gợi ý: Em xin kết thúc phần trình bày. Em cảm ơn thầy cô đã lắng nghe và mong nhận được góp ý về dữ liệu, giả định và thiết kế thực nghiệm.

Truy nguyên số liệu: Không có số liệu mới

## Slide 22 — Bảng tra nhanh số liệu ở kịch bản rủi ro cao

Phụ lục: không tính vào thời lượng chính.

Ý cần giữ: Dùng để đối chiếu, không đọc toàn bảng trong phần chính.

Lời nói gợi ý: Chỉ mở phụ lục này khi giảng viên hỏi con số cụ thể. Trước khi đọc, em nói rõ model, high scenario, metric và đơn vị. E[Cost], CI, VaR95 và CVaR95 đều tính theo nghìn USD proxy; residual tính theo phần trăm. Cột CI là half-width của Student-t CI95 quanh expected cost. Residual là tỷ lệ mean retained loss so với mean gross loss ban đầu trong cùng model và scenario.

Truy nguyên số liệu: seed_aggregation_ci95.csv

## Slide 23 — Ma trận thí nghiệm được giữ cố định trước khi so sánh

Phụ lục: không tính vào thời lượng chính.

Ý cần giữ: 72 cell không phải 72 tổ chức thật; đây là kích thước ma trận mô phỏng.

Lời nói gợi ý: Ma trận chính có 72 cell. Mỗi cell gồm 20.000 năm mô phỏng, tổng cộng 1,44 triệu năm. 3 seed được dùng cho tất cả scenario và strategy. Lognormal là baseline được giữ theo config, còn Gamma là biến thể có AIC tốt hơn. Em lưu samples và metric theo từng cell để có thể kiểm tra lại, thay vì chỉ giữ một con số trung bình cuối cùng.

Truy nguyên số liệu: metadata.json; experiment_results.csv

## Slide 24 — So sánh phần chênh lệch, không chỉ xếp hạng mean

Phụ lục: không tính vào thời lượng chính.

Ý cần giữ: Đọc dấu, khoảng tin cậy và phạm vi của kết luận.

Lời nói gợi ý: Ở slide này em tính chênh lệch trong từng seed trước, rồi mới tính mean và CI qua 3 cặp seed. Đây là cách đọc đúng hơn khi các chiến lược dùng chung sự cố mô phỏng. Dấu âm nghĩa là chi phí thấp hơn tự giữ. Khoảng này chỉ là uncertainty Monte Carlo có điều kiện; chưa bao gồm uncertainty của dữ liệu và chưa hiệu chỉnh nhiều phép so sánh.

Truy nguyên số liệu: paired_comparisons_ci95.csv → gamma/high/expected_cost

## Slide 25 — Tăng số năm mô phỏng chưa đủ để khẳng định ổn định

Phụ lục: không tính vào thời lượng chính.

Ý cần giữ: Không tuyên bố hội tụ chỉ vì tăng n.

Lời nói gợi ý: Em chạy trước ba mức kích thước mô phỏng trong config, cho đủ hai phân phối, mọi scenario, strategy và seed. Bảng này rút riêng high/combined. Em nhìn cả CVaR và CI tương đối, không chỉ nhìn một mean đẹp hơn. Các mức n dùng lại seed nhưng không phải các runs độc lập để gộp CI. Nếu CI còn rộng hoặc mean biến động, phải báo rằng bằng chứng hội tụ còn hạn chế.

Truy nguyên số liệu: convergence_runs.csv; convergence_summary.csv

## Slide 26 — Demo ngay trong terminal — không cần web

Phụ lục: không tính vào thời lượng chính.

Ý cần giữ: Mở sẵn terminal và report/Ket_qua_terminal.txt trước buổi bảo vệ.

Lời nói gợi ý: Em chạy run_demo.bat để hiện dữ liệu và kết quả ngay trong terminal. Mục A có nguồn và checksum; C có chi phí, VaR, CVaR và từng seed; E có sensitivity, ablation và optimization. Em chạy thêm với scenario low, rồi đổi distribution lognormal để thấy lựa chọn thay đổi. Không cần mở web hoặc upload dữ liệu. Nếu thiếu thời gian, dùng transcript đã lưu thay vì chạy lại pipeline.

Truy nguyên số liệu: README.md; results/latest.json

## Câu hỏi phản biện

Hỏi: Vì sao không làm Machine Learning?

Trả lời gợi ý: Đề yêu cầu so sánh quyết định quản trị rủi ro. Monte Carlo và decision analysis giải quyết trực tiếp câu hỏi đó. Không có classification task nên Accuracy không phải metric phù hợp.

Hỏi: Đã tái lập được gì từ paper?

Trả lời gợi ý: Tái lập có chọn lọc framework Coverage, Solvency, Data Collection, Incentives và mapping sang các chỉ số. Paper là nghiên cứu lịch sử; phần mô phỏng là extension của đồ án.

Hỏi: Dữ liệu có thật không?

Trả lời gợi ý: Đây là file nguồn bên ngoài từ Kaggle. UGRansome là dữ liệu dẫn xuất có synthetic signatures; USD được dùng làm proxy. Không khẳng định từng dòng là claim quan sát độc lập. Samples Monte Carlo là dữ liệu mô phỏng.

Hỏi: Lấy lambda ở đâu?

Trả lời gợi ý: Lambda cơ sở 0.9 là assumption trong config, không phải estimate từ số records. Dataset không có exposure denominator để tính frequency một tổ chức; vì vậy cần sensitivity cho frequency.

## Câu hỏi phản biện

Hỏi: Vì sao Lognormal cho số lớn hơn Gamma?

Trả lời gợi ý: Lognormal fit có sigma khoảng 3,19. Mean lý thuyết exp(mu + sigma²/2) nhạy với sigma, nên có thể cao hơn sample mean. Đây là model risk, được giữ và công bố bằng diagnostics và model comparison.

Hỏi: Gamma có AIC thấp hơn thì chắc chắn đúng hơn không?

Trả lời gợi ý: Không. AIC là so sánh tương đối trên mẫu fit. Cần kiểm tra ngoài mẫu, tail fit và uncertainty trước khi dùng để dự báo thực tế.

Hỏi: Vì sao CI Lognormal rộng?

Trả lời gợi ý: Tail rộng và rare extreme draws làm estimator biến động. Tăng n trong mỗi run chưa đủ thay thế việc khảo sát nhiều seed và parameter uncertainty. Em chưa khẳng định optimum ổn định.

Hỏi: Vì sao phải sửa cách dùng seed?

Trả lời gợi ý: Cùng seed chưa đủ nếu đổi lambda làm lệch số lượng severity draws. Poisson thinning dùng một envelope và cùng severity/uniform stream; giảm lambda giữ tập con incident. Đây là variance control, không sửa kết quả bằng tay và không thay thế external validation.

## Câu hỏi phản biện

Hỏi: CVaR khác VaR thế nào?

Trả lời gợi ý: VaR là ngưỡng phân vị. CVaR/Expected Shortfall là trung bình đúng phần đuôi trên theo khối lượng xác suất. Với 99 zero và một loss 100, CVaR95 bằng 20; regression test kiểm tra zero/ties và biên phân số.

Hỏi: Residual risk tại sao chưa bằng expected cost?

Trả lời gợi ý: Residual risk dùng retained cyber loss và chia cho baseline gross loss. Expected total cost còn cộng premium và control cost. Vì vậy có thể giảm residual risk nhưng tăng total cost.

Hỏi: Limit có phải mức payout tối đa không?

Trả lời gợi ý: Limit là layer trước coinsurance. Với limit=250.000 và coinsurance=90%, payout cap là 225.000 USD proxy. Policy áp dụng annual aggregate, không phải per-occurrence.

Hỏi: Optimization có phải global optimum?

Trả lời gợi ý: Không. Đây là phương án objective thấp nhất trong grid đã cấu hình và thỏa ngân sách fixed costs. Control/coverage scale theo quan hệ giá giả định; phải công khai điều đó.

## Câu hỏi phản biện

Hỏi: Vì sao phải tách seed chọn và đánh giá?

Trả lời gợi ý: Để không báo lại chính noise của các seed đã dùng để chọn phương án. Evaluation seeds khác selection seeds giúp kiểm tra lại, nhưng chưa thay thế external data validation.

Hỏi: Tests chứng minh mô hình đúng thực tế không?

Trả lời gợi ý: Tests kiểm tra implementation và các bất biến tài chính/toán học, không chứng minh assumptions phản ánh doanh nghiệp thật. External validity vẫn là giới hạn nghiên cứu.

Hỏi: Đóng góp riêng là gì?

Trả lời gợi ý: Khung quantitative operationalization, lưu provenance/samples/config, sửa CVaR zero/ties, so sánh hai distributions, sensitivity/ablation nhiều seed và budgeted optimizer có evaluation seeds riêng.

Hỏi: Nếu có thêm thời gian sẽ làm gì?

Trả lời gợi ý: Ưu tiên dữ liệu claims/incident có exposure rõ ràng; đánh giá tail fit và bootstrap parameter uncertainty; kiểm tra convergence qua nhiều seeds; rồi mô hình correlated incidents và policy per-occurrence.

## Tập dượt và demo

Nếu có 8 phút: nói ngắn phần giới thiệu/mục tiêu (slide 2–5); ưu tiên dữ liệu/mô hình (6–8), kết quả và model risk (9–12), rồi tóm tắt mở rộng (13–15) và kết luận (19). Không đọc toàn bộ bảng.

Nếu có 15 phút: theo thời lượng gợi ý, nói gọn tài liệu tham khảo/cảm ơn. Muốn thêm 1–2 phút demo terminal thì rút ngắn giới thiệu. Năm phụ lục chỉ mở khi được hỏi.

Demo: .\run_demo.bat --run "results/runs/20261207T215928Z_8ebbb2f7" --section A (nguồn/checksum); đổi A thành C (Gamma/high) hoặc E (mở rộng). Giữ nguyên --run và thêm --scenario high --distribution lognormal để chỉ model risk; --scenario low --distribution gamma để đổi scenario.

Nếu terminal lỗi tại buổi bảo vệ: dùng report/Ket_qua_terminal.txt, PDF và phụ lục. Không chỉnh số tay để khớp lời nói.

Không nói: “dữ liệu hoàn toàn thực”, “tốt hơn paper”, “Gamma chắc chắn đúng”, “optimizer tìm global optimum”, hoặc “CI là uncertainty đầy đủ của doanh nghiệp thật”.

Trước khi nộp: xác minh license/version/ngày tải snapshot; bổ sung thông tin nhóm; xem thử slide trên PowerPoint/máy chiếu; kiểm tra lại số của run nếu chạy pipeline mới.
