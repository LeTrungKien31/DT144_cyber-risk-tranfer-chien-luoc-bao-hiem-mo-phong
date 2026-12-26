"""Canonical strategy names and definitions shared by presentation outputs."""

STRATEGY_LABELS = {'self_retain': 'Risk Retention', 'control': 'Cyber Control',
                   'insurance': 'Cyber Insurance', 'control_plus_insurance': 'Control + Insurance'}

# Strategy names stay in English; explanations use consistent Vietnamese terms.
GLOSSARY = [
    'Chuyển giao rủi ro mạng (cyber risk transfer): chuyển một phần hậu quả tài chính sang bên khác theo hợp đồng.',
    'Cyber Control: chiến lược đầu tư biện pháp bảo vệ để giảm tần suất hoặc mức thiệt hại. Không đổi nhãn này thành Control hay Bảo vệ ở biểu đồ khác.',
    'Risk Retention: chiến lược tự giữ rủi ro. Cyber Insurance: chiến lược mua bảo hiểm mạng. Control + Insurance: chiến lược kết hợp bảo vệ và bảo hiểm. Giữ nguyên bốn tên tiếng Anh trong slide và demo.',
    'Tần suất (frequency): số sự cố trong một năm. Mức thiệt hại (severity): tổn thất của một sự cố.',
    'Tổn thất trước bảo hiểm (gross loss); khoản chi trả (payout); tổn thất giữ lại (retained loss): phần tổ chức vẫn phải chịu sau bảo hiểm.',
    'Phí bảo hiểm (premium); mức khấu trừ (deductible); hạn mức lớp tổn thất (layer limit): hạn mức áp dụng trước tỷ lệ chi trả.',
    'Đồng bảo hiểm (coinsurance): cơ chế chia sẻ tổn thất; q trong mô hình là tỷ lệ bên bảo hiểm chi trả.',
    'Hợp đồng theo tổng tổn thất năm (annual aggregate): khấu trừ và hạn mức áp dụng một lần trên tổng tổn thất cả năm, không cho từng sự cố.',
    'Chi phí kỳ vọng (expected cost), ký hiệu E[C]: bình quân tổng chi phí bảo vệ, phí bảo hiểm và tổn thất giữ lại.',
    'VaR (Value at Risk): ngưỡng phân vị của tổng chi phí. CVaR (Conditional Value at Risk), dùng theo Expected Shortfall: bình quân đúng phần đuôi trên, có trọng số biên khi cần.',
    'Rủi ro còn lại (residual risk): trong đồ án là tỷ số kỳ vọng tổn thất giữ lại trên kỳ vọng tổn thất ban đầu, không phải tổng chi phí.',
    'Khoảng tin cậy (confidence interval), viết tắt CI: CI95 dùng mức 95%. Cột ± CI95 là nửa độ rộng khoảng Student-t qua các lần chạy độc lập.',
    'Giá trị khởi tạo ngẫu nhiên (seed): số xác định luồng sinh ngẫu nhiên; cùng giá trị và cấu hình cho phép tái lập kết quả.',
    'Phân tích độ nhạy (sensitivity analysis): thay từng tham số. Phân tích loại bỏ thành phần (ablation analysis): bỏ từng cơ chế để đo đóng góp trong mô hình.',
    'Rủi ro mô hình (model risk): kết luận có thể thay đổi khi chọn phân phối hoặc giả định khác. AIC là tiêu chí so sánh độ phù hợp tương đối, không chứng minh mô hình đúng thực tế.',
    'Biến đại diện (proxy): số dùng thay cho đại lượng chưa đo trực tiếp. USD đại diện không phải giá trị bồi thường đã được xác minh.',
    'Bản dữ liệu lưu trên máy (local snapshot); mã kiểm tra SHA-256 (checksum): dùng để nhận diện đúng tệp, không chứng minh tính xác thực của từng bản ghi.',
    'Bốn thách thức của bài báo: Coverage (phạm vi bảo hiểm), Solvency (khả năng thanh toán), Data Collection (thu thập dữ liệu), Incentives (cơ chế khuyến khích). Đây không phải bốn chiến lược mô phỏng.',
    'Tên đề tài, tên bài báo, tên chiến lược, Monte Carlo, Poisson, Lognormal, Gamma, Pareto, Student-t, VaR, CVaR, AIC, CI, Python, CSV và lệnh/tên tệp được giữ nguyên. Không dịch các cờ lệnh hoặc tên cột dữ liệu.'
]
