# DT144 — Cyber risk transfer và chiến lược bảo hiểm mô phỏng

BẢN THẢO TỰ ĐỘNG TỪ KẾT QUẢ THỰC NGHIỆM. Người thực hiện cần bổ sung tên nhóm, lớp, giảng viên và rà soát trình bày trước khi nộp.

Experiment ID: 20261207T213600Z_f51d4247. Timestamp UTC: 2026-12-07T21:37:00.545763+00:00.

Nghiên cứu so sánh control, risk retention và cyber insurance bằng Monte Carlo trên severity proxy UGRansome; policy terms và annual frequency là giả định.

Tài liệu nền: Woods & Wolff (2025), DOI 10.1093/cybsec/tyae028. Phần tính toán là đóng góp mở rộng của đồ án.


# 1. Câu hỏi nghiên cứu và đối tượng đánh giá

Trong các điều kiện rủi ro khác nhau, một tổ chức nên phân bổ nguồn lực giữa cyber controls, tự giữ rủi ro và bảo hiểm như thế nào để giảm expected cost và residual risk?

Đơn vị đánh giá là một năm hoạt động mô phỏng của một tổ chức đại diện. Kết quả đo bằng USD proxy và tỷ lệ rủi ro giữ lại. Không suy ra tần suất của tổ chức từ số dòng network dataset.

Phạm vi gồm ba scenario low/medium/high, bốn chiến lược, hai lựa chọn severity distribution, sensitivity, ablation và grid optimization trong ngân sách.


# 2. Giả thuyết và tiêu chí đánh giá

H1: control giảm phần tổn thất ngẫu nhiên nhưng chi phí cố định có thể làm expected total cost tăng ở scenario thấp. H2: insurance giảm tail retained loss, song không luôn tối ưu expected cost. H3: khuyến nghị nhạy với frequency, severity và giả định hiệu quả control.

Các giả thuyết là phát biểu cần đối chiếu kết quả, không phải kết luận mặc định. So sánh mean, VaR95/99, CVaR95/99, residual risk, Student-t CI và thay đổi ranking giữa seeds.

Optimizer chọn theo mean cost + risk_weight × CVaR95 và kiểm tra lại trên ba seed khác. CI phản ánh Monte Carlo variability có điều kiện trên mô hình đã fit; chưa bao gồm uncertainty của dữ liệu và tham số.


# 3. Phiếu đọc và tái lập bài báo

PAPER: nghiên cứu lịch sử/khái niệm, sử dụng dữ liệu thứ cấp từ nguồn công khai, bao gồm thông tin thị trường insurance. Không có bộ thực nghiệm riêng để tái lập mô hình tính toán này. Framework gồm Coverage, Solvency, Data Collection và Incentives.

REPLICATION: triển khai có chọn lọc các khái niệm của framework và bảng ánh xạ nguồn → module → output. Không có bảng kết quả Monte Carlo của paper để so khớp số.

EXTENSION: mô hình compound Poisson, severity fit, control effects, annual aggregate policy, optimization và nghiên cứu độ nhạy.

Not exactly reproducible from available information: bộ tham số mô phỏng và target numerical results không được cung cấp cho mô hình DT144 này. Xem docs/paper_mapping.md.


# 4. Hạn chế và điểm cần kiểm chứng

1) Framework lịch sử không xác định một bộ tham số loss model. 2) Nguồn lịch sử có selection/reporting bias. 3) Quan hệ control–premium không được nhận diện nhân quả bằng pipeline này.

4) Proxy payout tail không mô hình đầy đủ vốn, tài sản và khả năng thanh toán insurer. 5) UGRansome là dữ liệu dẫn xuất có synthetic signatures, không phải claims portfolio.

6) Giả định độc lập các incident bỏ qua systemic/supply-chain risk. 7) Frequency, premium và hiệu quả control cần kiểm định bên ngoài. 8) Ba seeds có thể cho CI rộng khi tail nặng; nghiên cứu hội tụ ở mục 22 không thay thế parameter uncertainty.


# 5. Nguồn dữ liệu và provenance

File Kaggle sẵn có: data/raw/ugransome.csv. Dataset card: https://www.kaggle.com/datasets/nkongolo/ugransome-dataset . Nghiên cứu gốc UGRansome: https://doi.org/10.3390/info12100405 .

Raw SHA-256: 5468236e18279e0c067992707a0caedf6a4946fb2e95ed7e64a56c3034d3d0b7

Ngày tải và version Kaggle của bản local chưa được xác minh; ngày chuẩn bị dữ liệu không được dùng thay ngày tải. Giấy phép của snapshot cần xác nhận trước khi phân phối dữ liệu dẫn xuất.

Nguồn UGRansome mô tả kết hợp đặc trưng mạng và ransomware; nhãn SS chỉ synthetic signature. Không coi từng record là sự cố độc lập đã kiểm toán.


# 6. Schema và chất lượng dữ liệu

Số dòng raw: 149,043; số cột: 14; dòng thiếu ô: tổng 0; duplicate rows: 0; số dòng positive USD sau làm sạch: 149,043.

Chuẩn hóa alias Protcol → Protocol và SeddAddress → SeedAddress. Giữ nguyên file raw; chỉ chuẩn hóa trong DataFrame. Numeric USD không hữu hạn hoặc không dương được loại khỏi bước fit, có thống kê chất lượng.

Loại duplicate row sau chuẩn hóa. Giá trị USD bằng nhau ở các dòng khác nhau không tự động bị xóa: thiếu incident identifier để xác định chúng có cùng một sự kiện hay không.

| Prediction | Records |
| --- | --- |
| S | 66380 |
| A | 42561 |
| SS | 40102 |

# 7. EDA: phân phối USD proxy

Histogram sau log-transform hỗ trợ quan sát độ lệch và tail. Mô hình severity được fit trên toàn bộ positive USD để nghiên cứu mô phỏng; không có tác vụ classification hoặc train/test Accuracy.

Fit trên cùng dữ liệu để so AIC là in-sample model comparison, chưa chứng minh khả năng dự báo ngoài mẫu. Số records lớn không bảo đảm số incident độc lập lớn.


![7. EDA: phân phối USD proxy](..\figures\eda\loss_log_histogram.png)

# 8. Loss distribution và biến thể

Baseline distribution là lognormal theo config, không tự đổi baseline sau khi xem kết quả. Variant dùng candidate AIC tốt nhất khác baseline, hoặc alternative nếu baseline đã tốt nhất.

AIC thấp hơn biểu thị độ khớp tương đối trong tập candidates trên mẫu fit; không đủ bảo đảm mô tả đúng extreme tail. Pareto có shape <= 1 thì kỳ vọng lý thuyết không hữu hạn, không dùng để đưa khuyến nghị expected-cost hữu hạn.

Observed USD mean = 14,863.44; lognormal fitted theoretical mean = 290,710.17. Chênh lệch lớn là cảnh báo model risk; xem distribution_diagnostics.csv và gamma variant trước khi diễn giải recommendation.

Nghiên cứu sự khác biệt giữa model là stress test cho model risk, không phải tuyên bố vượt kết quả của paper.

| distribution | aic |
| --- | --- |
| gamma | 2943224.6 |
| lognormal | 2998981.31 |
| pareto | 3127830.88 |

![8. Loss distribution và biến thể](..\figures\eda\distribution_fit.png)

# 9. Frequency và scenario

Năm mô phỏng có số incident N ~ Poisson(lambda × scenario frequency multiplier). Tổng gross loss bằng tổng severity của N incident. Lambda không được ước lượng từ dataset thiếu exposure denominator.

Base lambda = 0.9. Mỗi cell có 20,000 năm mô phỏng; seeds = [42, 123, 2026].

Scenario multipliers là assumption nghiên cứu: low/medium/high thay đổi đồng thời frequency và severity. Sensitivity one-at-a-time tách ảnh hưởng từng tham số.

| Scenario | Frequency multiplier | Severity multiplier |
| --- | --- | --- |
| low | 0.6 | 0.75 |
| medium | 1.0 | 1.0 |
| high | 1.8 | 1.7 |

# 10. Cyber control và mô hình bảo hiểm

Frequency sau control = lambda × (1 − frequency reduction). Severity sau control = sampled loss × (1 − severity reduction). Hai tác động được mô hình độc lập; chưa hiệu chỉnh quan hệ nhân quả từ dữ liệu.

Policy áp dụng trên tổng loss cả năm: payout = coinsurance × min(max(annual loss − deductible, 0), limit). Limit ở đây là giới hạn layer trước coinsurance, không phải per-incident policy hoặc mức payout cap sau coinsurance.

Retained loss = annual gross loss − payout. Total cost = retained loss + control cost + effective premium. Premium discount là assumption cấu hình. Các cách diễn giải policy khác cần implementation và experiment riêng.


# 11. Baseline và protocol thực nghiệm

Bốn strategy: self_retain, control, insurance, control_plus_insurance. Self-retention là mốc không control/insurance, phù hợp so sánh chi phí và tổn thất còn lại.

Mọi strategy và scenario dùng toàn bộ seeds định trước. Poisson thinning ghép cùng incident tiềm năng trong một model/seed/n/envelope; giảm frequency giữ tập con. Không ghép từng năm giữa hai distributions hoặc các kích thước n khác nhau.

Ma trận chính có 72 cell summaries. Samples gross/payout/retained/total_cost lưu gzip từng cell và được trỏ bởi cột sample_file. Không chọn seed đẹp nhất.

| Strategy | Control cost | Premium | Deductible | Layer limit |
| --- | --- | --- | --- | --- |
| self_retain | 0.0 | 0.0 | 0.0 | 0.0 |
| control | 15000.0 | 0.0 | 0.0 | 0.0 |
| insurance | 0.0 | 18000.0 | 10000.0 | 250000.0 |
| control_plus_insurance | 15000.0 | 18000.0 | 10000.0 | 250000.0 |

# 12. Định nghĩa metric và khoảng tin cậy

VaR dùng linear sample quantile để tương thích workflow hiện có. CVaR được định nghĩa là Expected Shortfall của empirical distribution: lấy đúng khối lượng (1 − alpha) ở đuôi trên, cho phép trọng số phân số tại biên.

Ví dụ 99 số 0 và một số 100: CVaR95 = 20. Cách lấy mean mọi loss >= VaR có thể gộp toàn bộ khối zero và cho 1; lỗi này đã có regression test.

Residual risk = mean retained loss / mean gross loss của strategy self-retain cùng model/scenario/seed. CI95 của mean across seeds = t(0.975, n−1) × sample SD / sqrt(n), báo riêng với phân phối chi phí trong một run.


# 13. Expected cost: kết quả theo scenario

Bảng và hình sinh từ run hiện tại; đơn vị USD proxy/năm. Thanh sai số là CI95 across seeds. Fixed control/premium có thể làm strategy bảo vệ tốn kém hơn ở mức tổn thất thấp.

Không suy luận ý nghĩa thống kê chỉ từ thứ hạng mean. Đặc biệt, phân phối baseline lognormal fit có thể tạo tail xa ngoài quan sát; cần đọc cùng kết quả variant và độ ổn định.

| scenario | strategy | expected_cost_mean |
| --- | --- | --- |
| high | control | 325038.93 |
| high | control_plus_insurance | 313642.26 |
| high | insurance | 672403.97 |
| high | self_retain | 700410.09 |
| low | control | 57665.58 |
| low | control_plus_insurance | 67952.25 |
| low | insurance | 108122.86 |
| low | self_retain | 100573.25 |
| medium | control | 120958.51 |
| medium | control_plus_insurance | 125540.78 |
| medium | insurance | 232904.85 |
| medium | self_retain | 235133.92 |

![13. Expected cost: kết quả theo scenario](..\figures\expected_cost_ci95.png)

# 14. Tail risk và residual risk

CVaR95 đo mức chi phí bình quân trong 5% năm xấu nhất. Cùng expected cost, tail risk hỗ trợ diễn giải lựa chọn bảo hiểm của tổ chức ngại rủi ro.

Residual risk chỉ tính retained cyber loss, loại fixed costs; vì thế strategy giảm residual risk vẫn có thể tăng total cost. Tất cả VaR99/CVaR99 và payout metrics nằm trong experiment_results.csv.

| scenario | strategy | residual_risk_mean |
| --- | --- | --- |
| high | control | 0.44 |
| high | control_plus_insurance | 0.4 |
| high | insurance | 0.93 |
| high | self_retain | 1.0 |
| low | control | 0.43 |
| low | control_plus_insurance | 0.37 |
| low | insurance | 0.89 |
| low | self_retain | 1.0 |
| medium | control | 0.45 |
| medium | control_plus_insurance | 0.4 |
| medium | insurance | 0.91 |
| medium | self_retain | 1.0 |

![14. Tail risk và residual risk](..\figures\cvar95_ci95.png)

# 15. Độ ổn định và phân tích lỗi

Độ rộng CI được dùng để phát hiện cell có Monte Carlo variability lớn. Không xóa runs bất lợi hoặc dùng giá trị mean nhỏ để kết luận chắc chắn.

Cell có relative CI95 lớn nhất: low / self_retain; relative half-width = 55.96%.

Nguồn không ổn định: lognormal tail rộng; severity model không đại diện claims; annual-aggregate coverage khác per-occurrence; giả định Poisson độc lập. CI qua seed chưa đo sampling uncertainty của dữ liệu nguồn.

| scenario | strategy | relative_ci95 |
| --- | --- | --- |
| low | self_retain | 0.56 |
| low | insurance | 0.51 |
| medium | control | 0.28 |
| medium | control_plus_insurance | 0.26 |
| high | insurance | 0.22 |
| high | self_retain | 0.21 |

# 16. Sensitivity analysis

Bảy tham số được thay đổi riêng rẽ: frequency, severity, effectiveness, control cost, premium, deductible và limit. Mỗi mức multiplier chạy đủ seeds ở ba scenario.

Hình minh họa high scenario. So sánh độ dốc và thay đổi CVaR, không mặc định mọi tăng coverage đều có lợi về total cost. Những tổ hợp nonlinear chưa được khảo sát đầy đủ bằng one-at-a-time.

Số seed-level sensitivity rows: 189. Nguồn: raw_results/sensitivity_runs.csv.


![16. Sensitivity analysis](..\figures\sensitivity_parameters.png)

# 17. Ablation và đóng góp từng thành phần

Full model được so với bỏ riêng frequency effect, severity effect, insurance và premium discount. Khi bỏ insurance, premium cũng bằng 0; khi bỏ control effect đơn lẻ, control cost giữ nguyên để đo đóng góp giả định hiệu quả.

Đây là can thiệp trong mô hình, không phải bằng chứng nhân quả thực địa. Mọi biến thể, scenario và seed được giữ trong ablation_runs.csv; baseline distributions riêng ở ma trận chính kiểm tra distribution model risk.


![17. Ablation và đóng góp từng thành phần](..\figures\ablation.png)

# 18. Optimization và đánh giá độc lập

Grid objective = E[C] + 0.1 × CVaR95(C), subject to control cost + effective premium <= 35,000 USD proxy.

Control intensity nhân vào cost, frequency/severity reductions và discount. Coverage multiplier nhân premium và layer limit. Đây là quan hệ giá giả định tuyến tính, không phải quote của insurer.

Chọn theo mean objective trên seeds [42, 123, 2026]; kiểm tra lại trên [10042, 10123, 12026]. Chỉ báo optimum trong grid đã duyệt, không phải nghiệm toàn cục liên tục.

| scenario | control_intensity | coverage_multiplier | fixed_cost | evaluation_expected_cost |
| --- | --- | --- | --- | --- |
| high | 1.0 | 1.0 | 31200.0 | 340416.16 |
| low | 1.0 | 0.5 | 23100.0 | 61642.11 |
| medium | 1.0 | 1.0 | 31200.0 | 138576.4 |

# 19. Chi phí tính toán, tái lập và an toàn

Main experiment elapsed = 19.013 giây, gồm fit và lưu samples. Môi trường: Python 3.11.9, Windows-10-10.0.26300-SP0, AMD64 Family 23 Model 104 Stepping 1, AuthenticAMD.

pipeline_log.json lưu lệnh, exit codes, output và tổng runtime. environment.lock.txt chụp pip freeze của lần chạy. Nhiều sample files nén tốn storage, nên giữ theo run ID thay vì ghi đè.

Trust boundary là public CSV và configuration; kiểm tra finite/range/schema, không execute nội dung CSV. Không quét hệ thống thật. Không đưa thông tin định danh/secret mới vào artifacts. License snapshot còn cần xác nhận trước redistribution.

Tái lập: cài requirements-lock.txt, đặt raw snapshot đúng checksum, chạy run_windows.bat hoặc python scripts/run_pipeline.py. Dashboard đọc results/latest.json sau khi pipeline thành công.


# 20. Kết luận có điều kiện và công việc nộp bài

Kết quả hỗ trợ nghiên cứu trade-off giữa fixed costs và retained/tail loss trong mô hình đã khai báo. Khuyến nghị phụ thuộc scenario, risk weight, severity fit và policy terms. Không dùng kết quả để khẳng định superiority so với paper lịch sử hoặc tư vấn giá bảo hiểm thực tế.

Đóng góp riêng: quantitative operationalization của framework, validation/provenance, metric regression tests, repeated sensitivity/ablation, ngân sách grid optimization và evaluation seeds tách biệt.

Cần nhóm rà soát nguồn/giấy phép snapshot, phần tác giả, định dạng 20–30 trang theo Word và yêu cầu giảng viên; cập nhật slide/video theo run ID. Không giữ số liệu slide cũ nếu chưa đối chiếu artifact mới.

Nguồn: docs/assignment_alignment.md; DOI 10.1093/cybsec/tyae028; DOI 10.3390/info12100405; Kaggle nkongolo/ugransome-dataset. Chi tiết metric/config và raw samples nằm trong cùng run directory.


# 21. So sánh ghép cặp và đối chiếu giả thuyết

Ghép từng strategy với self-retain theo cùng model, scenario và seed. Báo cáo strategy − self-retain: giá trị âm là giảm chi phí. CI Student-t tính trên chênh lệch từng seed, không cộng hai sai số độc lập.

H1 được kiểm tra qua gross loss và total cost riêng: Poisson thinning cùng dòng ngẫu nhiên bảo đảm control không tăng gross loss khi effect không âm, nhưng không bảo đảm total cost giảm vì có fixed cost. H2 được kiểm tra bằng CVaR và expected cost ở từng cell; không khái quát cho mọi policy. H3 được đối chiếu bằng sensitivity và thay đổi ranking giữa distributions.

Bảng: Gamma/high, expected cost (USD proxy). Các CI là từng phép so sánh riêng, chưa hiệu chỉnh multiple comparisons; ba seed ít và không đại diện ba tổ chức quan sát độc lập. Không dùng kết quả này để khẳng định hiệu quả thực địa.

| strategy | n_pairs | mean_difference | ci95_lower | ci95_upper |
| --- | --- | --- | --- | --- |
| control | 3 | -7671.75 | -8712.89 | -6630.62 |
| control_plus_insurance | 3 | -3830.59 | -5315.27 | -2345.91 |
| insurance | 3 | -12259.63 | -13470.15 | -11049.12 |

# 22. Hội tụ và độ ổn định theo kích thước mô phỏng

Thiết kế khai báo trong config: sizes=[5000, 20000, 100000], seeds=[42, 123, 2026]; chạy cả hai distributions, ba scenario và bốn strategy. Tổng 216 seed-level rows, không bỏ mức có kết quả xấu.

Hình: high/combined, mean CVaR95 ± CI95 qua seed tại từng kích thước. Việc tăng n không bảo đảm CI giảm đơn điệu ở tail nặng. Các kích thước dùng lại seed nhưng không có prefix-coupling; không gộp chúng thành các runs độc lập hay suy từ một CI hẹp rằng đã hội tụ.

convergence_runs.csv giữ từng seed và runtime, convergence_summary.csv giữ mean/CI. Chẩn đoán này chỉ phản ánh nhiễu Monte Carlo có điều kiện, chưa khảo sát uncertainty của fit, event dependence hay lựa chọn dataset.


![22. Hội tụ và độ ổn định theo kích thước mô phỏng](..\figures\convergence.png)

# 23. Kiểm soát sai số và giới hạn triển khai

Sửa protocol so sánh: phiên bản cũ dùng cùng seed nhưng đổi lambda làm lệch số lượng/thứ tự severity draws. Phiên bản mới dùng một Poisson envelope cố định và uniform thinning, bảo toàn phân phối biên và tạo tập incident lồng nhau khi frequency giảm. Các run cũ giữ nguyên để kiểm toán, không so số giữa hai protocol như cùng một experiment.

Protocol: {'version': 'poisson_thinning_crn_v1', 'frequency_bound': 2.43, 'scope': 'same seed/model/n/envelope across scenarios and strategies; independent seeds'}. Cùng stream chỉ được hiểu trong một model/n/seed/envelope; không coi các phân phối khác nhau hoặc sample sizes khác nhau là cặp loss từng năm.

Study runtime cộng dồn: sensitivity 2.11s; ablation 0.51s; hội tụ 6.68s. Các phép đo không phải SLA và không chứng minh chi phí triển khai thực tế.

Bảng high/combined so CVaR ở kích thước nhỏ nhất/lớn nhất. Cần claims/exposure và định giá thực tế trước triển khai. Giấy phép/version/ngày tải local snapshot, thông tin nhóm và pagination Word vẫn phải được con người xác minh.

| Distribution | n nhỏ | CVaR95 nhỏ | n lớn | CVaR95 lớn | CI tương đối ở n lớn |
| --- | --- | --- | --- | --- | --- |
| gamma | 5000 | 53777.68 | 100000 | 54523.87 | 0.31% |
| lognormal | 5000 | 6464027.71 | 100000 | 6151268.44 | 38.42% |

# 24. Từ bốn thách thức đến code, hình và terminal

Bốn thách thức của paper là khung phân tích; tự giữ/control/insurance/kết hợp là bốn chiến lược thực nghiệm. Không coi hai danh sách này là tương đương.

Phạm vi bảo hiểm (Coverage): src/insurance.py: apply_insurance, coverage_summary. Chỉ số: deductible, coverage_limit, coinsurance, mean_payout, coverage_ratio/gap, limit_hit_rate. Hình: figures/framework_coverage.png.

Khả năng thanh toán (Solvency): src/metrics.py: summarize_payout_tail, var, cvar. Chỉ số: payout_var95/99, payout_cvar95/99, loss_ratio_proxy. Hình: figures/framework_payout_tail.png.

Thu thập dữ liệu (Data Collection): src/data_quality.py: load_ugransome, quality_report, clean_ugransome; src/loss_models.py: fit_candidate_distributions. Chỉ số: records, missing/duplicate/invalid USD, SHA-256, AIC, parameters. Hình: figures/eda/distribution_fit.png.

Cơ chế khuyến khích (Incentives): src/control.py: controlled_frequency, apply_severity_control, discounted_premium; src/experiment.py: run_experiment. Chỉ số: frequency/severity reduction, control_cost, premium_discount_rate, expected_cost, residual_risk. Hình: figures/framework_incentives.png.

Bảng đầy đủ: raw_results/paper_framework_mapping.csv và paper_framework_summary.json. Demo chính: run_demo.bat in A–E từ saved artifacts và manifest gắn run, không upload dữ liệu. Phần mở rộng ghi rõ baseline để tránh hiểu nhầm bộ lọc Gamma áp dụng cho study Lognormal. Dashboard cũ là tùy chọn, không cần cho buổi bảo vệ.

VaR/CVaR total cost đánh giá tổ chức; payout VaR/CVaR chỉ đại diện áp lực chi trả insurer, thiếu capital/reserves nên không xác nhận solvency đầy đủ. Hướng dẫn demo riêng mô tả thứ tự thao tác và cách giải thích từng hình.


![24. Từ bốn thách thức đến code, hình và terminal](..\figures\framework_coverage.png)
