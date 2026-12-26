from pathlib import Path
import pandas as pd
from streamlit.testing.v1 import AppTest
from test_prompt_completion import write_run


def app_at(tmp_path):
    target = tmp_path / 'dashboard.py'
    target.write_text(Path('dashboard.py').read_text(encoding='utf-8'), encoding='utf-8')
    return AppTest.from_file(str(target))


def test_vietnamese_dashboard_tabs_show_saved_values_and_follow_filter(tmp_path):
    raw = write_run(tmp_path / 'results')
    frame = pd.read_csv(raw / 'experiment_results.csv')
    low = frame.assign(scenario='low', expected_cost=frame.expected_cost+100,
                       var95=frame.var95+100, cvar95=frame.cvar95+100)
    pd.concat([frame, low]).to_csv(raw / 'experiment_results.csv', index=False)
    app = app_at(tmp_path).run(timeout=30)
    assert not app.exception
    assert [tab.label for tab in app.tabs] == [
        'A. Tổng quan', 'B. Mô hình', 'C. Kết quả', 'D. Bốn thách thức', 'E. Phân tích mở rộng']
    def cost_table():
        return next(item.value for item in app.dataframe if 'Chi phí kỳ vọng (USD proxy/năm)' in item.value.columns)
    assert cost_table().loc['Tự giữ rủi ro', 'Chi phí kỳ vọng (USD proxy/năm)'] == 20.
    app.selectbox(key='scenario').set_value('low').run(timeout=30)
    assert not app.exception
    assert cost_table().loc['Tự giữ rủi ro', 'Chi phí kỳ vọng (USD proxy/năm)'] == 120.
    assert not app.error


def test_missing_results_show_error_without_invented_metrics(tmp_path):
    app = app_at(tmp_path).run(timeout=30)
    assert not app.exception
    assert len(app.error) == 1
    assert not app.metric
    assert not app.dataframe


def test_custom_csv_is_not_presented_as_ugransome(tmp_path):
    write_run(tmp_path / 'results', bound_manifest=False)
    app = app_at(tmp_path).run(timeout=30)
    assert not app.exception
    assert not any('UGRansome là dataset' in item.value for item in app.info)
    assert any('chưa xác minh' in item.value.lower() for item in app.warning)


def test_malformed_study_has_explicit_error_not_app_exception(tmp_path):
    raw = write_run(tmp_path / 'results')
    pd.DataFrame({'wrong_column': [1]}).to_csv(raw / 'sensitivity_runs.csv', index=False)
    app = app_at(tmp_path).run(timeout=30)
    assert not app.exception
    assert len(app.error) == 1
    assert 'sensitivity_runs.csv' in app.error[0].value


def test_one_seed_is_not_shown_as_zero_uncertainty(tmp_path):
    raw = write_run(tmp_path / 'results')
    frame = pd.read_csv(raw / 'experiment_results.csv')
    frame[frame.seed == 42].to_csv(raw / 'experiment_results.csv', index=False)
    app = app_at(tmp_path).run(timeout=30)
    assert not app.exception
    assert any('không đủ seed' in item.value.lower() for item in app.caption)
