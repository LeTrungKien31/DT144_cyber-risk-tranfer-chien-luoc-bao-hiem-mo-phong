"""Read one saved DT144 run in the terminal. No server, network or simulation."""
from __future__ import annotations
import argparse
import math
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.artifacts import latest_run_directory
from src.dashboard_data import (load_dashboard_run, comparison_summary, FRAMEWORK_MAPPING,
                                SCENARIO_LABELS)
from scripts.presentation_terms import STRATEGY_LABELS


def number(value, percent=False):
    if value is None:
        return 'chưa xác minh'
    value = float(value)
    if not math.isfinite(value):
        return 'không xác định'
    return f'{value:.2%}' if percent else f'{value:,.2f}'


def text_table(headers, rows):
    rows = [[str(x) for x in row] for row in [headers, *rows]]
    widths = [max(len(row[i]) for row in rows) for i in range(len(headers))]
    lines = [' | '.join(value.ljust(width) for value, width in zip(row, widths)) for row in rows]
    lines.insert(1, '-+-'.join('-' * width for width in widths))
    return '\n'.join(lines)


def demo_command(run: str | Path, root: str | Path = ROOT) -> str:
    """Pin examples to their run; use a portable project-relative path if possible."""
    path = Path(run).resolve()
    try:
        path = path.relative_to(Path(root).resolve())
    except ValueError:
        pass
    return f'.\\run_demo.bat --run "{path.as_posix()}"'


def render_terminal(run: str | Path, scenario='high', distribution='gamma', section='all') -> str:
    """Format saved metrics; undefined or absent evidence stays explicitly absent."""
    if section not in ['all', *'ABCDE']:
        raise ValueError('Invalid terminal section; choose all, A, B, C, D or E')
    bundle = load_dashboard_run(run)
    results, metadata, manifest, tables = (bundle[k] for k in ['results', 'metadata', 'manifest', 'tables'])
    summary = comparison_summary(results, scenario, distribution)
    cfg = metadata.get('config', {})
    scope = results[(results.scenario == scenario) & (results.distribution == distribution)]
    lines = []
    def add(*values):
        lines.extend(str(x) for x in values)
    add('DT144 — DEMO TERMINAL / KẾT QUẢ ĐÃ LƯU',
        f'Run: {Path(run).resolve()}',
        f'Bộ lọc: {distribution} / {SCENARIO_LABELS.get(scenario, scenario)} ({scenario}); seeds={sorted(scope.seed.unique().tolist())}',
        'Đọc dữ liệu trên máy; không mở web, không upload, không sinh số thay thế.', '',
        'A. TỔNG QUAN VÀ DỮ LIỆU',
        'Câu hỏi: chọn tự giữ, cyber control hay insurance để cân bằng chi phí và rủi ro?',
        f"Nguồn: {manifest.get('dataset', 'chưa xác minh')}; {manifest.get('source_url', manifest.get('source', 'chưa xác minh URL'))}",
        f"Records: {manifest.get('rows_raw', 'chưa xác minh')}; thuộc tính: {manifest.get('columns', 'chưa xác minh')}; "
        f"ô thiếu: {manifest.get('missing_cells', 'chưa xác minh')}; dòng trùng: {manifest.get('duplicate_rows', 'chưa xác minh')}",
        f"Raw SHA-256: {manifest.get('raw_sha256', 'chưa xác minh')}",
        f"Input SHA-256 của run: {metadata.get('data_sha256', 'chưa xác minh')}",
        ('Loại đầu vào: Synthetic data — ' if str(metadata.get('data_source', '')).lower().startswith('synthetic')
         else 'Loại đầu vào: ') + str(metadata.get('data_source', 'chưa xác minh')),
        'UGRansome có synthetic signatures; USD là severity proxy, không phải claims độc lập.',
        'Frequency, control và policy là assumptions; ngày tải/version/license chưa xác minh thì không suy đoán.', '',
        'B. MÔ HÌNH VÀ ĐIỀU KIỆN SO SÁNH',
        f"Bộ lọc: {distribution} / {SCENARIO_LABELS.get(scenario, scenario)} ({scenario})",
        f"Seed đã lưu: {sorted(scope.seed.unique().tolist())}; năm mô phỏng/cell: "
        f"{cfg.get('experiment', {}).get('n_simulations', 'chưa ghi nhận')}",
        f"Lambda cơ sở: {cfg.get('frequency', {}).get('lambda', 'chưa ghi nhận')}; "
        f"scenario: {cfg.get('scenarios', {}).get(scenario, 'chưa ghi nhận')}",
        'N ~ Poisson(lambda); gross = tổng severity của N sự cố trong một năm.',
        'Control giảm frequency/severity. Payout = q × min(max(gross − deductible, 0), layer limit).',
        'Retained = gross − payout. Total cost = control cost + effective premium + retained.',
        'Policy annual aggregate; hạn mức trước coinsurance q. So sánh dùng common random numbers.', '',
        'C. SO SÁNH CHIẾN LƯỢC — USD PROXY / NĂM',
        'E[C]: chi phí bình quân; VaR95: ngưỡng 95%; CVaR95: TB đúng 5% năm xấu nhất.',
        'Còn lại = mean retained / mean gross ban đầu. CI95 = half-width Student-t qua các seed.')
    rows = []
    for strategy, row in summary.iterrows():
        rows.append([STRATEGY_LABELS.get(strategy, strategy), number(row.expected_cost_mean),
                     number(row.expected_cost_ci95), number(row.var95_mean), number(row.cvar95_mean),
                     number(row.residual_risk_mean, True)])
    add(text_table(['Chiến lược', 'E[C]', '± CI95', 'VaR95', 'CVaR95', 'Còn lại'], rows))
    cheapest = summary.expected_cost_mean.idxmin()
    tail_best = summary.cvar95_mean.idxmin()
    add(f'Mean thấp nhất: {STRATEGY_LABELS.get(cheapest, cheapest)}. CVaR95 thấp nhất: {STRATEGY_LABELS.get(tail_best, tail_best)}.',
        'Đây là thứ hạng mô tả có điều kiện, không phải chứng minh một chiến lược luôn tốt nhất.',
        'CI chỉ đo nhiễu Monte Carlo khi cố định data/model, không phải toàn bộ bất định thực tế.', '',
        'Từng seed — để đối chiếu, không chọn chỉ seed đẹp:',
        text_table(['Seed', 'Chiến lược', 'E[C]', 'CVaR95'], [
            [r.seed, STRATEGY_LABELS.get(r.strategy, r.strategy), number(r.expected_cost), number(r.cvar95)]
            for r in scope.sort_values(['seed', 'strategy']).itertuples()]), '',
        'D. BỐN THÁCH THỨC CỦA PAPER (KHÔNG PHẢI BỐN CHIẾN LƯỢC)',
        'Paper lịch sử/khái niệm; mô hình Monte Carlo là EXTENSION của đồ án.')
    for item in FRAMEWORK_MAPPING:
        add(f"- {item['challenge']}: {item['meaning']}", f"  Code: {item['functions']}",
            f"  Metric: {item['metrics']}", f"  Giới hạn: {item['limitation']}")
    add('Chỉ số chi trả theo đúng bộ lọc C (USD proxy/năm):', text_table(
        ['Chiến lược', 'Payout TB', 'Được bảo hiểm', 'Khoảng trống', 'Payout CVaR95'], [
            [STRATEGY_LABELS.get(strategy, strategy), number(row.get('mean_payout_mean')),
             number(row.get('coverage_ratio_mean'), True), number(row.get('coverage_gap_ratio_mean'), True),
             number(row.get('payout_cvar95_mean'))] for strategy, row in summary.iterrows()]))
    add('', 'E. PHÂN TÍCH MỞ RỘNG',
        f"Sensitivity / ablation / optimization: baseline {cfg.get('loss_model', {}).get('baseline', 'chưa ghi nhận')}; "
        'không tự đổi theo bộ lọc distribution ở phần C.')
    for key, columns, grouping in [
        ('sensitivity', ['parameter', 'multiplier', 'cvar95'], ['parameter', 'multiplier']),
        ('ablation', ['variant', 'cvar95'], ['variant']),
    ]:
        frame = tables[key]
        frame = frame[frame.scenario == scenario] if not frame.empty else frame
        add(f'\n{key.title()}:')
        if frame.empty:
            add('Chưa có kết quả đã lưu cho scenario này; không tạo số thay thế.')
        else:
            means = frame[columns].groupby(grouping, as_index=False).mean()
            add(text_table([*grouping, 'CVaR95 TB (USD proxy)'], [
                [*[getattr(r, c) for c in grouping], number(r.cvar95)] for r in means.itertuples()]))
    frame = tables['optimization']
    frame = frame[frame.scenario == scenario] if not frame.empty else frame
    add('\nOptimization: E[C] + weight × CVaR95; fixed costs ≤ budget (không phải tổng loss cả năm).')
    if frame.empty:
        add('Chưa có kết quả optimization đã lưu.')
    else:
        for r in frame.to_dict('records'):
            add(f"Control intensity={r.get('control_intensity', 'chưa ghi nhận')}; coverage multiplier={r.get('coverage_multiplier', 'chưa ghi nhận')}",
                f"Fixed costs={number(r['fixed_cost'])}; budget={number(r['budget'])}; "
                f"E[C] evaluation={number(r['evaluation_expected_cost'])} ± {number(r.get('evaluation_expected_cost_ci95'))}")
        add(f"Evaluation seeds riêng: {cfg.get('optimization', {}).get('evaluation_seeds', 'chưa ghi nhận')}. Chỉ tối ưu trong grid.")
    frame = tables['convergence']
    if not frame.empty:
        frame = frame[(frame.scenario == scenario) & (frame.distribution == distribution)]
        if 'control_plus_insurance' in set(frame.strategy):
            frame = frame[frame.strategy == 'control_plus_insurance']
    add('\nConvergence — bộ lọc C; ưu tiên chiến lược kết hợp:')
    if frame.empty:
        add('Chưa có kết quả convergence đã lưu.')
    else:
        add(text_table(['Chiến lược', 'Năm/cell', 'CVaR95', '± CI95'], [
            [r.strategy, r.n_simulations, number(r.cvar95_mean), number(r.cvar95_ci95)]
            for r in frame.sort_values(['strategy', 'n_simulations']).itertuples()]))
    add('Không gộp các mức n thành runs độc lập; tail Lognormal còn bất ổn.', '',
        'KẾT LUẬN: chọn chiến lược phụ thuộc scenario, severity model và khả năng chịu rủi ro.',
        'Đối chiếu CSV: raw_results/experiment_results.csv; metadata.json; samples/; pipeline_log.json.',
        f'Đổi ví dụ: {demo_command(run)} --scenario low --distribution gamma --section C',
        f'Xem model risk: {demo_command(run)} --scenario high --distribution lognormal --section C')
    if section != 'all':
        start = next(i for i, line in enumerate(lines) if line.startswith(section + '. '))
        stop = next((i for i in range(start + 1, len(lines))
                     if any(lines[i].startswith(letter + '. ') for letter in 'ABCDE')), len(lines))
        lines = [*lines[:4], '', *lines[start:stop]]
    return '\n'.join(lines) + '\n'


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', type=Path, help='Saved run; default results/latest.json')
    parser.add_argument('--scenario', default='high')
    parser.add_argument('--distribution', default='gamma')
    parser.add_argument('--section', choices=['all', *'ABCDE'], default='all', help='Focus on one section')
    parser.add_argument('--save', type=Path, help='Save UTF-8 transcript to a NEW file')
    args = parser.parse_args(argv)
    for stream in [sys.stdout, sys.stderr]:
        if hasattr(stream, 'reconfigure'):
            stream.reconfigure(encoding='utf-8')
    try:
        run = args.run if args.run is not None else latest_run_directory(ROOT)
        output = render_terminal(run, args.scenario, args.distribution, args.section)
        if args.save:
            with args.save.open('x', encoding='utf-8') as file:
                file.write(output)
        print(output, end='')
    except (OSError, ValueError, KeyError) as error:
        parser.exit(2, f'LỖI: {error}\nKiểm tra run đã lưu hoặc chạy .\\run_windows.bat; không dùng số giả.\n')


if __name__ == '__main__':
    main()
