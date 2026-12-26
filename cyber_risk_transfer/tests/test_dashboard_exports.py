import json
from zipfile import ZipFile
from xml.etree import ElementTree as ET
import pandas as pd
from test_prompt_completion import write_run


def add_money_metrics(raw):
    path = raw / 'experiment_results.csv'
    frame = pd.read_csv(path)
    frame['mean_payout'] = 3.
    frame['payout_var95'] = 5.
    frame['payout_cvar95'] = 7.
    frame['control_cost'] = (frame.strategy == 'control') * 5.
    frame['effective_premium'] = 0.
    frame['mean_residual_loss'] = frame.expected_cost - frame.control_cost
    frame.to_csv(path, index=False)


def test_dashboard_export_links_framework_metrics_and_real_figures(tmp_path):
    from scripts.generate_dashboard import export_dashboard
    raw = write_run(tmp_path)
    add_money_metrics(raw)
    export_dashboard(tmp_path)
    def reject_constant(value):
        raise AssertionError('Nonstandard JSON number: ' + value)
    payload = json.loads((raw / 'paper_framework_summary.json').read_text(encoding='utf-8'), parse_constant=reject_constant)
    assert payload['high|gamma|control']['coverage']['mean_payout'] == 3.
    assert payload['high|gamma|control']['solvency']['loss_ratio_proxy'] is None
    mapping = pd.read_csv(raw / 'paper_framework_mapping.csv')
    assert len(mapping) == 4
    for name in ['framework_coverage.png', 'framework_payout_tail.png', 'framework_incentives.png']:
        assert (tmp_path / 'figures' / name).stat().st_size > 1000


def test_demo_guide_uses_saved_numbers_and_valid_docx(tmp_path):
    from scripts.generate_demo_guide import generate_demo_guide
    write_run(tmp_path)
    generate_demo_guide(tmp_path)
    text = (tmp_path / 'report/Huong_dan_demo.md').read_text(encoding='utf-8')
    assert '20.00' in text  # mean of the three saved self-retain costs: 10,20,30.
    assert 'A. Tổng quan' in text and 'E. Phân tích mở rộng' in text
    assert 'không phải hồ sơ bồi thường' in text
    assert 'Nguồn UGRansome của run' not in text  # Fixture has no verified dataset identity.
    with ZipFile(tmp_path / 'report/Huong_dan_demo.docx') as archive:
        ET.fromstring(archive.read('word/document.xml'))
