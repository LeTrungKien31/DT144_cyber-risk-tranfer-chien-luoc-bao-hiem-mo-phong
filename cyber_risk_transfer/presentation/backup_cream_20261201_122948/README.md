# DT144 — Cyber risk transfer và chiến lược bảo hiểm mô phỏng

Đối chiếu đề `144.docx`: [docs/assignment_alignment.md](docs/assignment_alignment.md).
Quy tắc coding agent: [AGENTS.md](AGENTS.md).

## Câu hỏi và đóng góp

Trong các điều kiện rủi ro khác nhau, một tổ chức nên phân bổ nguồn lực giữa cyber
controls, risk retention và cyber insurance thế nào để giảm expected cost và residual risk?

Paper nền Woods & Wolff (2025), DOI `10.1093/cybsec/tyae028`, là nghiên cứu lịch sử.
Project vận dụng Coverage/Solvency/Data Collection/Incentives; Monte Carlo, severity fitting,
sensitivity/ablation và optimization là phần mở rộng DT144. Xem [paper mapping](docs/paper_mapping.md).

## Dữ liệu sẵn có

Pipeline dùng `data/raw/ugransome.csv` từ Kaggle `nkongolo/ugransome-dataset`.
UGRansome là dataset dẫn xuất cho anomaly detection, có synthetic signatures. Cột USD
là severity proxy; không coi mỗi dòng là một claim/sự cố độc lập. Frequency và điều khoản
insurance/control là assumption cấu hình. Ngày tải, version và license local snapshot
còn cần xác minh. Raw bytes được giữ nguyên, checksum ghi trong manifest và log.

## Setup Windows

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements-lock.txt
```

`requirements-lock.txt` pin scientific stack đã kiểm tra. Mỗi run lưu thêm toàn bộ
`pip freeze` trong `environment.lock.txt` để replay môi trường cụ thể.

## Chạy từ đầu

```powershell
.\run_windows.bat
# hoặc dùng interpreter đã cài dependencies:
python scripts/run_pipeline.py
```

Workflow: validate local raw → prepare → tests → main experiments → EDA/fit →
sensitivity/ablation/optimization → figures/report. Không cần script download Kaggle.
Nếu thiếu raw, đặt snapshot đã tải vào đường dẫn trên; chương trình báo lỗi rõ ràng.

Mỗi lần tạo `results/runs/<UTC_timestamp>_<id>/`, chứa:

- `raw_results/experiment_results.csv`: từng model/scenario/strategy/seed và đường dẫn samples.
- `samples/cell_*.csv.gz`: gross loss, payout, retained loss và total cost của từng năm mô phỏng.
- `raw_results/seed_aggregation_ci95.csv`: mean/SD/Student-t CI95 across seeds.
- `raw_results/sensitivity_runs.csv`, `ablation_runs.csv`, `optimization_runs.csv`, `optimization_best.csv`.
- `figures/`: EDA, cost, CVaR, sensitivity, ablation, CI plots từ saved results.
- `report/report.md`, `report/report.docx`: bản thảo báo cáo 21 phần; cần rà soát Word trước nộp.
- `report/slides.pptx`, `report/demo_script.md`: slide cập nhật từ run và kịch bản quay demo.
- `raw_results/metadata.json`, `environment.lock.txt`, `pipeline_log.json`, `logs/run.log`.

`results/latest.json` trỏ tới run thành công gần nhất; kết quả cũ giữ tại chỗ.

## Lệnh riêng lẻ

Chọn `results/manual_run` chưa tồn tại. Main tạo folder này; các bước sau bổ sung artifacts.

```powershell
python scripts/validate_data.py
python scripts/prepare_data.py
python -m pytest
python main.py --data data/processed/losses.csv --out results/manual_run
python scripts/eda.py --out results/manual_run
python scripts/run_studies.py --out results/manual_run
python scripts/generate_report.py --out results/manual_run
```

Chạy một study: `python scripts/sensitivity.py --out results/manual_run`;
thay `sensitivity.py` bằng `ablation.py` hoặc `optimization.py` khi cần.
Study từ chối ghi đè CSV cùng tên. Muốn run mới, chọn folder mới.
Demo tổng hợp chỉ dùng qua `python main.py --demo --out results/demo_run`.

## Model và protocol

Annual incidents ~ Poisson(lambda); severity candidates Lognormal/Gamma/Pareto.
Ba scenario, bốn strategy và ba seeds nằm trong `config/scenarios.yaml`.
Insurance là annual aggregate: `payout = coinsurance * min(max(gross - deductible, 0), limit)`;
limit là layer trước coinsurance. `Total cost = retained loss + control cost + effective premium`.

VaR là linear quantile; CVaR là empirical Expected Shortfall với trọng số biên phân số,
kể cả distribution có nhiều zero/ties. Report dùng 95% và 99%. Seed CI dùng Student-t;
không diễn giải thành CI của rủi ro thực tế hoặc uncertainty từ data fit.

Optimization duyệt grid intensity/coverage, objective `E[C] + risk_weight * CVaR95(C)`,
với `control_cost + effective_premium <= budget`. Premium scale theo coverage là assumption.
Chọn trên ba selection seeds và đánh giá lại trên ba seeds tách biệt. Grid optimum không
phải global optimum trong không gian liên tục.

## Dashboard

```powershell
.venv\Scripts\python -m streamlit run dashboard.py
```

Dashboard đọc run từ `results/latest.json`; hiển thị provenance, bốn paper-framework cards,
metrics, optimization, ablation và tải bản thảo báo cáo. Khi chưa có run mới, root legacy
results có thể hiển thị: cần chạy pipeline để áp dụng metric/protocol đã sửa.

## Trước khi nộp

Rà soát terms dữ liệu, nhóm tác giả, references, pagination báo cáo 20–30 trang theo quy định;
rà soát slides mới và quay video theo kịch bản của run. Xem [DATASET_NOTICE.md](DATASET_NOTICE.md).
Không trình bày numerical experiments như kết quả paper đã tái tạo chính xác.

## Slide bảo vệ và hướng dẫn trình bày

Bản thiết kế mới: `presentation/DT144_Bao_ve_20261201/DT144_Bao_ve.pptx`.
Thư mục này có PDF, ảnh xem trước từng slide và `Huong_dan_thuyet_trinh.docx` / `.md`.
Hướng dẫn gồm lời nói theo slide, thời lượng gợi ý, cách đọc metric và câu hỏi phản biện.
`Nguon_so_lieu.json` ghi run ID và checksum các CSV/log đã dùng; không thay số bằng tay.

Sinh lại từ run gần nhất vào một thư mục **chưa tồn tại**:

```powershell
.venv\Scripts\python scripts/build_presentation.py --out presentation/bao_ve_run_moi
```

Muốn chọn run cụ thể, thêm `--run results/runs/<run_id>`.
Deck có 17 slide chính (gồm trang mở đầu) và 2 phụ lục; lời thoại gợi ý khoảng 13 phút.
Các diagram và biểu đồ trong PPTX là shape/text chỉnh sửa được; PDF giữ bố cục để trình chiếu.
