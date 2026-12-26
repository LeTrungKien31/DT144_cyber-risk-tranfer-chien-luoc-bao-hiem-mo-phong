"""A Vietnamese lecturer-demo guide derived from one saved run."""
from pathlib import Path
import argparse
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.dashboard_data import load_dashboard_run, comparison_summary, SCENARIO_LABELS
from scripts.demo_terminal import demo_command
from scripts.presentation_terms import GLOSSARY, STRATEGY_LABELS


def generate_demo_guide(run: str | Path) -> None:
    from scripts.generate_report import write_docx
    run = Path(run)
    demo = demo_command(run)
    bundle = load_dashboard_run(run)
    results, metadata, manifest = (bundle[k] for k in ['results', 'metadata', 'manifest'])
    cfg = metadata.get('config', {})
    known_ugransome = manifest.get('dataset') == 'UGRansome'
    distribution = 'gamma' if 'gamma' in set(results.distribution) else results.distribution.iloc[0]
    scenario = 'high' if 'high' in set(results.scenario) else results.scenario.iloc[0]
    summary = comparison_summary(results, scenario, distribution)
    context = f'{distribution.title()} / {SCENARIO_LABELS.get(scenario, scenario)}'
    sections = []
    def add(title, *paragraphs):
        sections.append({'title': title, 'paragraphs': list(paragraphs)})

    add('HƯỚNG DẪN THUYẾT TRÌNH DEMO DT144 — 5–8 PHÚT',
        'Tên đề tài: Cyber risk transfer và chiến lược bảo hiểm mô phỏng.',
        f'Mã lần chạy: {run.name}. Tất cả lệnh dưới đây cố định mã này; không trộn số liệu của bản cũ.',
        'Dùng cùng DT144_Bao_ve.pptx và Huong_dan_thuyet_trinh.docx. Demo bằng cửa sổ dòng lệnh, không mở trang web, không tải dữ liệu lên mạng và không cần dịch vụ AI.',
        'Giữ tên chiến lược Risk Retention, Cyber Control, Cyber Insurance, Control + Insurance bằng tiếng Anh; phần giải thích dùng tiếng Việt. Đọc bảng thuật ngữ trước khi tập nói.')
    for start in range(0, len(GLOSSARY), 6):
        add(f'Thuật ngữ thống nhất — phần {start//6+1}', *GLOSSARY[start:start+6])

    add('1. Chuẩn bị trước buổi bảo vệ',
        'Mở PowerShell tại thư mục chứa README.md và run_demo.bat. Phóng to chữ, tắt thông báo; mở sẵn slide PDF và thư mục kết quả. Điền tên nhóm/GVHD trước khi nộp.',
        'Nếu chưa có môi trường, chạy trước buổi bảo vệ từng lệnh riêng: python -m venv .venv; tiếp theo .venv\\Scripts\\python -m pip install -r requirements-lock.txt.',
        ('Đặt bản dữ liệu Kaggle đã có tại data/raw/ugransome.csv. Không đưa khóa truy cập vào dự án; không gọi dữ liệu tổng hợp là quan sát thực.' if known_ugransome else
         'Tên bộ dữ liệu chưa xác minh là UGRansome. Cần kiểm tra nguồn, cột dữ liệu, cấu hình và mã kiểm tra riêng; không dùng thông tin UGRansome mặc định để mô tả tệp tùy chọn.'),
        'Chạy toàn bộ quy trình trước buổi bảo vệ bằng .\\run_windows.bat. Mỗi lần tạo thư mục mới; results/latest.json chỉ cập nhật khi mọi bước thành công. Không cần chạy lại toàn quy trình khi demo.',
        f'Lệnh demo nhanh: {demo} --section C',
        'Bỏ --section để in đủ A–E; chọn một chữ A/B/C/D/E để chỉ in mục cần chiếu. Lệnh chỉ đọc kết quả đã lưu, không mô phỏng lại hoặc mở máy chủ.',
        'Giữ nguyên cờ lệnh: --run chọn thư mục kết quả; --section chọn mục; --scenario chọn low/medium/high; --distribution chọn gamma/lognormal. Không dịch tên cột, đường dẫn và cờ khi nhập.')
    add('2. A. Tổng quan và dữ liệu — 45 giây',
        f'Nhập: {demo} --section A',
        'Nói: “Đồ án so sánh Risk Retention, Cyber Control, Cyber Insurance và Control + Insurance để cân bằng chi phí kỳ vọng với rủi ro còn lại.”',
        f"Nguồn đã ghi nhận: {manifest.get('dataset', 'chưa xác minh tên bộ dữ liệu')}; {manifest.get('rows_raw', 'chưa xác minh')} bản ghi, {manifest.get('columns', 'chưa xác minh')} thuộc tính; ô thiếu: {manifest.get('missing_cells', 'chưa xác minh')}; dòng trùng: {manifest.get('duplicate_rows', 'chưa xác minh')}.",
        'Chỉ vào SHA-256 để xác nhận đúng tệp, không đọc hết mã. Mã kiểm tra không chứng minh từng bản ghi là thật.',
        'Với UGRansome, USD là biến đại diện mức thiệt hại, không phải hồ sơ bồi thường độc lập; bộ dữ liệu có dấu hiệu tổng hợp. Phiên bản, giấy phép, ngày tải chưa xác minh phải nói rõ; ngày xử lý không thay ngày tải.')
    add('3. B. Mô hình và giả định — 60 giây',
        f'Nhập: {demo} --section B',
        'Nói theo chuỗi: kiểm tra dữ liệu → ước lượng phân phối mức thiệt hại → ghép tần suất giả định → Monte Carlo → áp dụng chiến lược → tính chỉ số.',
        f"Số năm mỗi tổ hợp: {cfg.get('experiment', {}).get('n_simulations', 'chưa ghi nhận')}; giá trị khởi tạo: {cfg.get('experiment', {}).get('seeds', 'chưa ghi nhận')}; lambda cơ sở: {cfg.get('frequency', {}).get('lambda', 'chưa ghi nhận')}.",
        'Mỗi năm N ~ Poisson(lambda); tổng tổn thất bằng tổng thiệt hại của N sự cố. Cyber Control giảm tần suất và/hoặc mức thiệt hại. Các chiến lược dùng chung sự cố tiềm năng để giảm nhiễu so sánh.',
        'Khoản chi trả = q × min(max(tổn thất − khấu trừ, 0), hạn mức). Tổn thất giữ lại = tổn thất trước bảo hiểm − khoản chi trả. Tổng chi phí = chi phí bảo vệ + phí bảo hiểm sau giảm phí + tổn thất giữ lại.',
        'Hợp đồng theo tổng tổn thất năm; hạn mức đứng trước tỷ lệ q nên khoản trả tối đa là q nhân hạn mức. Lambda không suy từ số dòng vì thiếu số tổ chức và thời gian theo dõi. Hiệu quả bảo vệ, phí và điều khoản là giả định.')
    chart_speech = []
    for name, row in summary.iterrows():
        chart_speech.append(f"{STRATEGY_LABELS.get(name,name)}: E[C]={row.expected_cost_mean:,.2f}, VaR95={row.var95_mean:,.2f}, CVaR95={row.cvar95_mean:,.2f} USD đại diện/năm; rủi ro còn lại={row.residual_risk_mean:.2%}.")
    add('4. C. Kết quả và sự đánh đổi — 90 giây',
        f'Nhập: {demo} --section C',
        f'Nói điều kiện trước số liệu: {context}. Số sau là trung bình giữa các lần chạy, không phải quan sát doanh nghiệp thực.',
        'E[C] là chi phí kỳ vọng; VaR95 là ngưỡng phân vị 95%, không phải chi phí lớn nhất. CVaR95 là bình quân đúng 5% năm có tổng chi phí cao nhất. Rủi ro còn lại là kỳ vọng tổn thất giữ lại chia kỳ vọng tổn thất ban đầu.',
        *chart_speech,
        'Chọn hai dòng để nói, không đọc cả bảng. Nêu chiến lược có chi phí kỳ vọng thấp nhất và chiến lược có CVaR95 thấp nhất; nếu khác nhau thì đó là sự đánh đổi chi phí–rủi ro.',
        'Cột ± CI95 là nửa độ rộng khoảng tin cậy Student-t giữa các lần chạy. Khoảng này chỉ đo nhiễu Monte Carlo, chưa gồm bất định dữ liệu/tham số; thứ hạng trung bình chưa chứng minh ý nghĩa thống kê.',
        'Terminal dùng dấu chấm thập phân, dấu phẩy hàng nghìn; slide dùng định dạng Việt Nam và có thể đổi sang nghìn/triệu USD đại diện. Phải quy về cùng đơn vị khi đối chiếu.')
    add('5. Đổi kịch bản và phân phối — 45 giây',
        f'Giữ Gamma, đổi sang rủi ro thấp: {demo} --scenario low --distribution gamma --section C',
        f'Giữ rủi ro cao, đổi sang Lognormal: {demo} --scenario high --distribution lognormal --section C',
        'Nói: “Kết luận phụ thuộc kịch bản và phân phối mức thiệt hại. Khi đổi mô hình, quy mô chi phí và thứ hạng có thể thay đổi.” Chỉ vào bộ lọc trước khi đọc số mới.',
        'AIC thấp chỉ phản ánh độ phù hợp tương đối trong mẫu ước lượng. Không khẳng định Gamma đúng thực tế hoặc giấu các kết quả Lognormal bất ổn.',
        f'Quay về bảng trên slide: {demo} --scenario {scenario} --distribution {distribution} --section C')
    add('6. D. Bốn thách thức của bài báo — 45 giây',
        f'Nhập: {demo} --section D',
        'Bài báo là nghiên cứu lịch sử/khái niệm. Bốn thách thức là góc phân tích, không phải bốn chiến lược mô phỏng.',
        'Phạm vi bảo hiểm: khoản chi trả, tỷ lệ tổn thất được chuyển giao, khoảng trống và chạm hạn mức.',
        'Khả năng thanh toán: VaR/CVaR khoản chi trả đại diện áp lực chi trả; thiếu vốn, dự phòng và tái bảo hiểm nên chưa chứng minh bên bảo hiểm đủ khả năng thanh toán.',
        'Thu thập dữ liệu: nguồn, chất lượng, mã kiểm tra và độ phù hợp phân phối. Cơ chế khuyến khích: hiệu quả bảo vệ và giảm phí giả định thay đổi chi phí/rủi ro.',
        'Phân biệt CVaR khoản chi trả của bên bảo hiểm với CVaR tổng chi phí của tổ chức. Tên hàm/cột in ở phần đối chiếu là định danh kỹ thuật, không đọc nguyên văn.')
    add('7. E. Phân tích mở rộng — 60 giây',
        f'Nhập: {demo} --section E',
        'Độ nhạy: thay một tham số, giữ các phần còn lại. Loại bỏ thành phần: bỏ tác động giảm tần suất, giảm mức thiệt hại, bảo hiểm hoặc giảm phí để đo đóng góp trong mô hình.',
        'Bỏ bảo hiểm thì bỏ cả phí; bỏ riêng tác động bảo vệ vẫn giữ chi phí bảo vệ. Các phân tích này và tối ưu dùng mô hình cơ sở trong cấu hình, không tự đổi sang Gamma theo C. Hội tụ đi theo bộ lọc bảng C.',
        f"Tối ưu: ngân sách {cfg.get('optimization', {}).get('budget', 'chưa ghi nhận')}; trọng số rủi ro {cfg.get('optimization', {}).get('risk_weight', 'chưa ghi nhận')}; mục tiêu E[C] + trọng số × CVaR95; chi phí cố định không vượt ngân sách.",
        f"Giá trị khởi tạo đánh giá riêng: {cfg.get('optimization', {}).get('evaluation_seeds', 'chưa ghi nhận')}. Chỉ tốt nhất trong lưới thử; ngân sách không phải trần tổn thất năm.",
        'Hội tụ: xem cả CVaR95 và khoảng tin cậy khi tăng số năm mô phỏng. Không gộp các cỡ mẫu dùng lại giá trị khởi tạo thành các lần độc lập; không chọn riêng kết quả đẹp.')
    add('8. Kết luận và giới hạn — 30 giây',
        'Nói: “Khung thực nghiệm giúp so sánh chi phí và rủi ro đuôi dưới các giả định rõ ràng. Chiến lược phù hợp phụ thuộc kịch bản, phân phối, giá bảo vệ/bảo hiểm và mức chấp nhận rủi ro.”',
        'Giới hạn: USD đại diện; thiếu mã hồ sơ bồi thường và mức phơi nhiễm; dấu hiệu tổng hợp; Poisson độc lập; tham số giả định; số lần chạy ít, khoảng tin cậy có điều kiện.',
        'Đóng góp là khung so sánh tái lập, có mẫu mô phỏng, kiểm thử và phân tích mở rộng. Không tuyên bố tái tạo chính xác kết quả số hoặc tốt hơn bài báo lịch sử.')
    add('9. Phản biện ngắn',
        'Dữ liệu có thật không: tệp Kaggle bên ngoài là dữ liệu dẫn xuất có dấu hiệu tổng hợp; USD là biến đại diện. Không coi từng dòng là hồ sơ bồi thường độc lập.',
        'Vì sao không dùng học máy: đây là bài toán quyết định rủi ro; mô phỏng và phân tích quyết định phù hợp trực tiếp, không có nhiệm vụ phân loại riêng.',
        'CVaR khi có nhiều số 0: lấy đúng phần đuôi và trọng số biên. Với 99 số 0 và một tổn thất 100, CVaR95 bằng 20; có kiểm thử hồi quy.',
        'Kiểm thử đạt chưa chứng minh giả định đúng thực tế. Khoảng tin cậy hẹp chưa chứng minh bên bảo hiểm đủ vốn hoặc chiến lược luôn tốt nhất.',
        'Giảm rủi ro còn lại chưa chắc giảm tổng chi phí vì phải trả chi phí bảo vệ và phí bảo hiểm.')
    add('10. Dự phòng và kiểm tra cuối',
        f'Bản terminal tĩnh: {run.as_posix()}/report/Ket_qua_terminal.txt. Nếu lệnh lỗi, mở bản này cùng PDF và phụ lục; không sửa số tay.',
        'Nếu thiếu tệp hoặc sai đường dẫn: dừng, đọc lỗi, kiểm tra thư mục dự án và --run. Không thay bằng số tự tạo. Có thể dùng .venv\\Scripts\\python scripts/demo_terminal.py với cùng các cờ để bỏ qua .bat.',
        'Quay video: giới thiệu mã lần chạy; trình diễn A → B → C → đổi điều kiện → D → E → kết luận. Đây là kịch bản ghi hình, không khẳng định video đã được quay.',
        'Kiểm tra PowerPoint/Word và máy chiếu; điền thông tin nhóm; xác minh điều kiện sử dụng/phiên bản/ngày tải. Khi chạy lại quy trình phải lấy slide, hướng dẫn và số của cùng mã mới.')
    out = run / 'report'
    out.mkdir(parents=True, exist_ok=True)
    write_docx(sections, out / 'Huong_dan_demo.docx', font_name='Times New Roman')
    (out / 'Huong_dan_demo.md').write_text('\n\n'.join('# ' + s['title'] + '\n\n' + '\n\n'.join(s['paragraphs']) for s in sections), encoding='utf-8')
    print(f'Demo guide: {out / "Huong_dan_demo.docx"}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    generate_demo_guide(parser.parse_args().out)
