"""Vietnamese presentation of saved DT144 artifacts; no simulation in the UI."""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import streamlit as st
from src.artifacts import latest_run_directory
from src.dashboard_data import (load_dashboard_run, comparison_summary, paper_framework_cards,
                                FRAMEWORK_MAPPING, STRATEGY_LABELS, SCENARIO_LABELS)

ROOT = Path(__file__).resolve().parent
st.set_page_config(page_title='DT144 — Chuyển giao rủi ro mạng', layout='wide')
st.title('DT144 — Chuyển giao rủi ro mạng')
st.caption('So sánh cyber control, tự giữ rủi ro và bảo hiểm bằng Monte Carlo')
try:
    RUN = latest_run_directory(ROOT)
    bundle = load_dashboard_run(RUN)
except (OSError, ValueError, KeyError, TypeError) as error:
    st.error(f'Chưa có kết quả hợp lệ để trình bày: {error}. Chạy run_windows.bat từ project; không dùng số liệu minh họa thay thế.')
    st.stop()

results, metadata, manifest, tables = (bundle[k] for k in ['results', 'metadata', 'manifest', 'tables'])
cfg = metadata.get('config', {})
st.caption(f"Mã lần chạy: {RUN.name} | Nguồn đầu vào: {metadata.get('data_source', 'chưa ghi nhận')}")
if metadata.get('data_source') == 'synthetic_demo_offline':
    st.warning('Đây là Synthetic data để thử code, không phải kết quả từ UGRansome. Đặt file Kaggle vào data/raw/ugransome.csv và chạy pipeline.')
elif manifest.get('dataset') == 'UGRansome':
    st.info('UGRansome là dataset dẫn xuất có synthetic signatures. USD chỉ là severity proxy, không phải claims độc lập. Frequency, control và policy terms là giả định thực nghiệm.')
else:
    st.warning('Nguồn CSV tùy chọn hoặc chưa xác minh tên dataset trong manifest của run. Không tự coi đây là UGRansome hay claims thực; các assumptions vẫn phải kiểm tra riêng.')
if not manifest:
    st.warning('Run thiếu manifest gắn với đầu vào; không lấy chất lượng dữ liệu từ lần prepare khác. Chạy pipeline mới để bổ sung provenance.')

left, center, right = st.columns(3)
scenarios = sorted(results.scenario.unique())
distributions = sorted(results.distribution.unique())
strategies = sorted(results.strategy.unique())
scenario = left.selectbox('Kịch bản rủi ro', scenarios, key='scenario',
                          index=scenarios.index('high') if 'high' in scenarios else 0,
                          format_func=lambda x: SCENARIO_LABELS.get(x, x))
distribution = center.selectbox('Phân phối tổn thất', distributions, key='distribution', format_func=str.title)
strategy = right.selectbox('Chiến lược xem chi tiết', strategies, key='strategy',
                          index=strategies.index('control_plus_insurance') if 'control_plus_insurance' in strategies else 0,
                          format_func=lambda x: STRATEGY_LABELS.get(x, x))
try:
    summary = comparison_summary(results, scenario, distribution)
except ValueError as error:
    st.error(str(error))
    st.stop()
scope = results[(results.scenario == scenario) & (results.distribution == distribution)]
selected = scope[scope.strategy == strategy]
cards = paper_framework_cards(selected, manifest)
context = f'{distribution.title()} / kịch bản {SCENARIO_LABELS.get(scenario, scenario)}'


def number(value, percent=False):
    return '—' if value is None or not np.isfinite(value) else (f'{value:.1%}' if percent else f'{value:,.2f}')


def metric_chart(metric, title, percent=False):
    scale = 100 if percent else 1
    values = summary[metric + '_mean'] * scale
    intervals = summary[metric + '_ci95'] * scale
    estimable = intervals.notna() & values.notna()
    fig, ax = plt.subplots(figsize=(7, 4.3))
    ax.bar([STRATEGY_LABELS.get(x, x) for x in summary.index], values,
           color=['#8D9DA3', '#517D8C', '#0E8178', '#C56F45'])
    if estimable.any():
        ax.errorbar(np.arange(len(values))[estimable], values[estimable], yerr=intervals[estimable],
                    fmt='none', capsize=4, color='black')
    if not estimable.all():
        st.caption('Không đủ seed hoặc thiếu metric để ước lượng một số CI95; bỏ thanh sai số, không thay CI bằng 0.')
    ax.set(title=title + '\n' + context, xlabel='Chiến lược',
           ylabel='% tổn thất ban đầu' if percent else 'USD proxy / năm')
    ax.tick_params(axis='x', labelrotation=12)
    fig.tight_layout(); st.pyplot(fig, width='stretch'); plt.close(fig)


def study_chart(frame, index, columns, title, xlabel):
    if frame.empty:
        st.warning('Chưa có study cho lựa chọn này; không tạo kết quả thay thế.')
        return
    means = frame.groupby([index, columns]).cvar95.mean().unstack(columns)
    fig, ax = plt.subplots(figsize=(8, 4.5))
    means.plot(marker='o', ax=ax) if index == 'multiplier' else means.plot.bar(ax=ax)
    ax.set(title=title, xlabel=xlabel, ylabel='CVaR95 total cost (USD proxy/năm)')
    ax.tick_params(axis='x', labelrotation=15)
    fig.tight_layout(); st.pyplot(fig, width='stretch'); plt.close(fig)


overview, model, outcome, framework, extensions = st.tabs([
    'A. Tổng quan', 'B. Mô hình', 'C. Kết quả', 'D. Bốn thách thức', 'E. Phân tích mở rộng'])

with overview:
    st.subheader('Bối cảnh và mục tiêu nghiên cứu')
    st.write('Tổ chức nên phân bổ nguồn lực giữa cyber control, tự giữ rủi ro và cyber insurance như thế nào để cân bằng chi phí kỳ vọng và tổn thất lớn?')
    st.write('Paper nền: Woods & Wolff (2025), “A history of cyber risk transfer”, DOI 10.1093/cybsec/tyae028. Đây là nghiên cứu lịch sử/khái niệm sử dụng nguồn thứ cấp. Monte Carlo, fit phân phối và optimization trong đồ án là phần mở rộng định lượng, không phải thuật toán gốc của paper.')
    st.markdown('**Bốn thách thức của paper khác với bốn chiến lược được so sánh.**')
    st.dataframe(pd.DataFrame([
        ['Tự giữ rủi ro', 'Không trả phí bảo vệ; giữ toàn bộ tổn thất.'],
        ['Control', 'Trả chi phí cố định để giảm frequency và severity.'],
        ['Bảo hiểm', 'Trả premium để chuyển một phần tổn thất theo policy.'],
        ['Control + Bảo hiểm', 'Kết hợp hai lớp bảo vệ, vẫn có retained loss.']],
        columns=['Chiến lược', 'Ý nghĩa']), hide_index=True, width='stretch')
    a, b, c = st.columns(3)
    a.metric('Bản ghi nguồn', number(manifest.get('rows_raw')))
    b.metric('Số thuộc tính', number(manifest.get('columns')))
    c.metric('Seed độc lập trong ma trận', str(results.seed.nunique()))
    st.write('Nguồn dữ liệu:', manifest.get('source', 'Chưa có manifest của run'))
    st.write('Giấy phép:', manifest.get('license', 'Chưa xác minh'))
    st.write('Version:', manifest.get('version', 'Chưa xác minh'))
    st.write('Ngày tải đã ghi nhận:', manifest.get('retrieval_date_recorded') or 'Chưa xác minh; ngày prepare không thay thế ngày tải')
    st.caption('Mạch trình bày: vấn đề → mục tiêu → data → model → protocol → kết quả → thảo luận → kết luận. Không dùng mô hình/chỉ số của BiModalNet cho DT144.')

with model:
    st.subheader('Quy trình từ dữ liệu đến quyết định')
    st.code('CSV đầu vào → Validation → Làm sạch → Fit severity\n'
            '                       + Frequency giả định trong config\n'
            '→ Control (lambda / severity) → Monte Carlo → Insurance\n'
            '→ Retained loss + fixed costs → VaR / CVaR / Expected cost\n'
            '→ So sánh strategy / scenario → Sensitivity / Ablation / Optimization', language=None)
    st.latex(r'N\sim Poisson(\lambda),\quad G=\sum_{i=1}^{N}L_i')
    st.latex(r'P=q\min(\max(G-d,0),u),\quad R=G-P,\quad C=c_{control}+premium+R')
    st.write('G: gross loss sau control; P: payout; R: retained loss; d: deductible; u: layer limit trước coinsurance q. Policy áp dụng annual aggregate, không phải từng incident.')
    if cfg:
        a, b, c = st.columns(3)
        a.metric('Năm mô phỏng / cell', number(cfg.get('experiment', {}).get('n_simulations')))
        b.metric('Lambda cơ sở (giả định)', number(cfg.get('frequency', {}).get('lambda')))
        c.metric('Tổ hợp đã lưu', str(len(results)))
        st.write('Seeds:', cfg.get('experiment', {}).get('seeds', []))
        st.write('Protocol ghép random stream:', metadata.get('random_protocol', 'Run cũ chưa ghi protocol'))
        if cfg.get('scenarios'):
            st.dataframe(pd.DataFrame(cfg['scenarios']).T.rename(columns={
                'frequency_multiplier': 'Hệ số frequency (giả định)', 'severity_multiplier': 'Hệ số severity (giả định)'}), width='stretch')
        if cfg.get('strategies'):
            st.dataframe(pd.DataFrame(cfg['strategies']).T, width='stretch')
    else:
        st.warning('Run cũ thiếu cấu hình; không suy ngược tham số từ kết quả.')
    if not tables['fits'].empty:
        st.subheader('Ước lượng phân phối severity')
        st.dataframe(tables['fits'].sort_values('aic'), hide_index=True, width='stretch')
    st.caption('AIC là so sánh in-sample giữa candidates, không xác nhận extreme tail ngoài mẫu. Không estimate annual frequency từ số records vì thiếu exposure denominator. Control/premium/discount là assumptions, không được hiệu chỉnh nhân quả từ dataset này.')

with outcome:
    st.subheader('So sánh bốn chiến lược — ' + context)
    st.caption('Trung bình theo seed; thanh sai số là Student-t CI95 của estimator giữa seed, không phải SD của annual loss hay toàn bộ uncertainty thực tế.')
    a, b = st.columns(2)
    with a:
        metric_chart('expected_cost', '1. Chi phí kỳ vọng')
        st.write('Chi phí bình quân gồm control + effective premium + retained loss. Không chọn chỉ theo cột thấp nhất khi rủi ro đuôi còn lớn.')
        metric_chart('cvar95', '3. CVaR95 total cost')
        st.write('Trung bình đúng khối lượng 5% năm có total cost xấu nhất; khác VaR là một ngưỡng. CVaR95 xử lý cả zero/ties và biên phân số.')
    with b:
        metric_chart('var95', '2. VaR95 total cost')
        st.write('Ngưỡng phân vị 95% của total cost; không phải tổn thất cực đại và không cho biết toàn bộ mức nghiêm trọng phía trên ngưỡng.')
        metric_chart('residual_risk', '4. Rủi ro còn lại', percent=True)
        st.write('Mean retained cyber loss / mean gross loss của self-retain cùng model/scenario/seed. Không cộng premium và control cost vào tử số; baseline không có loss thì tỷ lệ không xác định.')
    display_columns = {'expected_cost_mean': 'Chi phí kỳ vọng (USD proxy/năm)',
        'expected_cost_ci95': '± CI95 chi phí', 'var95_mean': 'VaR95 (USD proxy/năm)',
        'cvar95_mean': 'CVaR95 (USD proxy/năm)', 'residual_risk_mean': 'Rủi ro còn lại (tỷ lệ)',
        'mean_payout_mean': 'Payout TB (USD proxy/năm)', 'n_runs': 'Số seed'}
    display = summary[[c for c in display_columns if c in summary]].rename(columns=display_columns)
    display.index = [STRATEGY_LABELS.get(x, x) for x in display.index]
    st.dataframe(display, width='stretch')
    cheapest = summary.expected_cost_mean.idxmin(); safest = summary.cvar95_mean.idxmin()
    st.write(f'Trong {context}, mean chi phí thấp nhất: {STRATEGY_LABELS.get(cheapest, cheapest)}; mean CVaR95 thấp nhất: {STRATEGY_LABELS.get(safest, safest)}. Đây là xếp hạng mô tả có điều kiện, không chứng minh chiến lược luôn tốt nhất hoặc khác biệt có ý nghĩa thống kê.')
    st.download_button('Tải bảng kết quả đang chọn (CSV)', display.to_csv().encode('utf-8-sig'), 'DT144_so_sanh.csv', mime='text/csv')

with framework:
    st.subheader('Bốn thách thức của paper → mô hình và kết quả')
    st.caption(context + ' | Chiến lược chi tiết: ' + STRATEGY_LABELS.get(strategy, strategy))
    for item, key in zip(FRAMEWORK_MAPPING, ['coverage', 'solvency', 'data_collection', 'incentives']):
        st.markdown('### ' + item['challenge'])
        st.write(item['meaning'])
        values = cards[key]
        if key == 'coverage':
            a, b, c = st.columns(3)
            a.metric('Tỷ lệ tổn thất được bảo hiểm', number(values['coverage_ratio'], True))
            b.metric('Khoảng trống bảo hiểm', number(values['coverage_gap_ratio'], True))
            c.metric('Payout TB (USD proxy/năm)', number(values['mean_payout']))
            st.caption('Tỷ lệ annual loss vượt layer: ' + number(values['limit_hit_rate'], True) + '. Khi không mua coverage, đây không phải chỉ báo insurer thiếu khả năng chi trả.')
        elif key == 'solvency':
            a, b, c = st.columns(3)
            a.metric('Payout VaR95 (USD proxy)', number(values['payout_var95']))
            b.metric('Payout CVaR95 (USD proxy)', number(values['payout_cvar95']))
            c.metric('Payout CVaR99 (USD proxy)', number(values['payout_cvar99']))
            st.caption('Mean payout / effective premium: ' + number(values['loss_ratio_proxy'], True) + ' (không xác định nếu premium = 0). Khác với CVaR total cost trong tab C.')
        elif key == 'data_collection':
            a, b, c = st.columns(3)
            a.metric('Records USD hợp lệ', number(values['records']))
            b.metric('Tỷ lệ ô thiếu', number(values['missing_rate'], True))
            c.metric('Tỷ lệ dòng trùng', number(values['duplicate_rate'], True))
            st.write('USD statistics:', manifest.get('usd_statistics', {}))
            st.write('Prediction counts:', manifest.get('prediction_counts', {}))
            st.code('Raw SHA-256: ' + manifest.get('raw_sha256', 'chưa có') + '\nProcessed SHA-256: ' + manifest.get('processed_loss_sha256', 'chưa có'), language=None)
        else:
            a, b, c = st.columns(3)
            a.metric('Giảm frequency (giả định)', number(values['frequency_reduction'], True))
            b.metric('Giảm severity (giả định)', number(values['severity_reduction'], True))
            c.metric('Chi phí control (USD proxy/năm)', number(values['control_cost']))
            st.caption('Premium discount giả định: ' + number(values['premium_discount_rate'], True))
        st.write('Hàm xử lý:', item['functions'])
        st.caption('Chỉ số: ' + item['metrics'])
        st.warning(item['limitation'])
        image = RUN / item['figure']
        if image.is_file():
            st.image(str(image), caption='Hình đã lưu: baseline/scenario ghi trên hình, không tự thay theo filter. Các chỉ số phía trên theo lựa chọn hiện tại.')
    st.dataframe(pd.DataFrame(FRAMEWORK_MAPPING).rename(columns={
        'challenge':'Thách thức', 'meaning':'Câu hỏi', 'functions':'Tệp và hàm',
        'metrics':'Chỉ số', 'figure':'Hình trong run', 'limitation':'Giới hạn'}), hide_index=True, width='stretch')

with extensions:
    st.subheader('Độ nhạy, ablation và ổn định')
    baseline = cfg.get('loss_model', {}).get('baseline', 'chưa ghi nhận')
    st.info(f'Sensitivity, ablation và optimization đã lưu dùng baseline {baseline}. Sensitivity/ablation áp dụng Control + Insurance / {scenario}; không đổi sang {distribution} theo filter. Convergence và paired comparison bên dưới theo phân phối đang chọn.')
    sens = tables['sensitivity']
    if not sens.empty:
        st.markdown('### Phân tích độ nhạy (Sensitivity)')
        study_chart(sens[sens.scenario == scenario], 'multiplier', 'parameter',
                    'Độ nhạy CVaR95 — ' + baseline + ' / ' + scenario, 'Hệ số nhân tham số (giả định)')
        st.caption('Mỗi lần thay một tham số, giữ đủ seed; effect có thể phi tuyến. Đây không phải ước lượng nhân quả của control.')
    else:
        st.warning('Chưa có sensitivity_runs.csv.')
    abl = tables['ablation']
    if not abl.empty:
        st.markdown('### Loại bỏ thành phần (Ablation)')
        study_chart(abl[abl.scenario == scenario], 'variant', 'scenario',
                    'Ablation — ' + baseline + ' / ' + scenario, 'Thành phần bị loại bỏ')
        st.caption('Bỏ insurance thì bỏ cả premium; bỏ riêng control effect vẫn giữ control cost. Đây là đóng góp giả định của thành phần, không tạo baseline yếu để thắng.')
    else:
        st.warning('Chưa có ablation_runs.csv.')
    st.markdown('### So sánh ghép cặp và độ ổn định giữa seed')
    paired = tables['paired']
    if not paired.empty:
        st.dataframe(paired[(paired.scenario == scenario) & (paired.distribution == distribution)], hide_index=True, width='stretch')
    st.dataframe(scope[['seed','strategy','expected_cost','var95','cvar95','residual_risk']], hide_index=True, width='stretch')
    st.caption('Paired difference = strategy − self-retain trong từng seed. CI95 chưa hiệu chỉnh nhiều phép so sánh; không phải uncertainty đầy đủ của dữ liệu, fit hoặc doanh nghiệp thật.')
    conv = tables['convergence']
    if not conv.empty:
        st.markdown('### Hội tụ theo số năm mô phỏng')
        chosen = conv[(conv.scenario == scenario) & (conv.distribution == distribution) & (conv.strategy == strategy)].sort_values('n_simulations')
        st.dataframe(chosen, hide_index=True, width='stretch')
        if not chosen.empty:
            fig, ax = plt.subplots(figsize=(8, 4))
            ax.errorbar(chosen.n_simulations, chosen.cvar95_mean, yerr=chosen.cvar95_ci95, marker='o', capsize=4)
            ax.set(title='Hội tụ CVaR95 — ' + context, xlabel='Năm mô phỏng / seed', ylabel='CVaR95 total cost (USD proxy/năm)', xscale='log')
            fig.tight_layout(); st.pyplot(fig, width='stretch'); plt.close(fig)
        st.caption('Không gộp các mức n thành runs độc lập. CI có thể rộng hoặc không giảm đơn điệu với tail nặng; tăng n không tự chứng minh hội tụ.')
    else:
        st.warning('Chưa có convergence_summary.csv.')
    st.markdown('### So sánh kịch bản')
    cols = [c for c in ['expected_cost','cvar95','residual_risk','mean_payout'] if c in results]
    st.dataframe(results[results.distribution == distribution].groupby(['scenario','strategy'])[cols].mean(), width='stretch')
    st.markdown('### Tối ưu trong ngân sách (Optimization)')
    opt = tables['optimization']
    if not opt.empty:
        st.dataframe(opt[opt.scenario == scenario], hide_index=True, width='stretch')
        st.write('Objective: E[Cost] + risk_weight × CVaR95. Ngân sách chỉ ràng buộc control cost + effective premium, không chặn retained cyber loss.')
        st.write('Seeds chọn:', cfg.get('experiment', {}).get('seeds', []), '| Seeds đánh giá riêng:', cfg.get('optimization', {}).get('evaluation_seeds', []))
        st.caption('Chỉ tốt nhất trong grid theo assumptions hiện tại; chưa là nghiệm toàn cục liên tục hoặc báo giá bảo hiểm thực tế.')
    else:
        st.warning('Chưa có optimization_best.csv.')

st.divider()
st.caption('Giới hạn: USD proxy; Poisson độc lập chưa có systemic risk; policy/control giả định; AIC in-sample; CI có điều kiện. Không khẳng định một chiến lược luôn tốt nhất hay đã kiểm chứng đầy đủ khả năng thanh toán insurer.')
for filename, label in [('report/report.docx','Tải báo cáo'), ('report/Huong_dan_demo.docx','Tải hướng dẫn demo'),
                        ('presentation/DT144_Bao_ve.pptx','Tải slide bảo vệ')]:
    file = RUN / filename
    if file.is_file():
        st.download_button(label, file.read_bytes(), file_name=file.name, key=filename)
