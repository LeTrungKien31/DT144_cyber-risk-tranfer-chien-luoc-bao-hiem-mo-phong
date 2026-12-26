"""Terminal demo must read saved results, not start a web app or simulate data."""
import json
import subprocess
import sys
from pathlib import Path
import pytest
from test_prompt_completion import write_run


def test_terminal_reports_saved_metrics_and_missing_studies(tmp_path):
    from scripts.demo_terminal import render_terminal
    write_run(tmp_path)
    text = render_terminal(tmp_path, scenario='high', distribution='gamma')
    assert '321' in text and 'run-raw' in text
    assert '20.00' in text and '25.00' in text
    assert '22.00' in text and '50.00%' in text
    assert 'Chưa có' in text and 'claims' in text
    assert 'Cyber Control' in text and 'Risk Retention' in text
    assert all(f'{letter}.' in text for letter in 'ABCDE')
    assert 'http://localhost' not in text


def test_terminal_selection_and_cli_fail_clearly_without_fake_results(tmp_path):
    from scripts.demo_terminal import render_terminal
    write_run(tmp_path)
    with pytest.raises(ValueError, match='No saved results'):
        render_terminal(tmp_path, scenario='low', distribution='gamma')
    command = [sys.executable, str(Path('scripts/demo_terminal.py').resolve()),
               '--run', str(tmp_path / 'missing')]
    result = subprocess.run(command, cwd=tmp_path, capture_output=True, encoding='utf-8')
    assert result.returncode != 0
    assert 'LỖI' in result.stderr
    assert '20.00' not in result.stdout


def test_terminal_cli_works_outside_project_and_does_not_overwrite(tmp_path):
    write_run(tmp_path / 'run')
    output = tmp_path / 'transcript.txt'
    command = [sys.executable, str(Path('scripts/demo_terminal.py').resolve()),
               '--run', str(tmp_path / 'run'), '--save', str(output)]
    result = subprocess.run(command, cwd=tmp_path, capture_output=True, encoding='utf-8')
    assert result.returncode == 0, result.stderr
    saved = output.read_text(encoding='utf-8')
    assert '20.00' in saved and '321' in saved
    result = subprocess.run(command, cwd=tmp_path, capture_output=True, encoding='utf-8')
    assert result.returncode != 0
    assert output.read_text(encoding='utf-8') == saved


def test_terminal_unknown_manifest_is_not_labeled_kaggle(tmp_path):
    from scripts.demo_terminal import render_terminal
    write_run(tmp_path, bound_manifest=False)
    text = render_terminal(tmp_path)
    assert 'Nguồn: chưa xác minh' in text
    assert 'Records: chưa xác minh' in text


def test_terminal_rejects_corrupt_saved_metrics(tmp_path):
    from scripts.demo_terminal import render_terminal
    raw = write_run(tmp_path)
    metadata = json.loads((raw / 'metadata.json').read_text())
    metadata['input_manifest']['processed_loss_sha256'] = 'changed'
    (raw / 'metadata.json').write_text(json.dumps(metadata))
    with pytest.raises(ValueError, match='hash mismatch'):
        render_terminal(tmp_path)


def test_terminal_can_focus_on_one_section_for_presenting(tmp_path):
    from scripts.demo_terminal import render_terminal
    write_run(tmp_path)
    text = render_terminal(tmp_path, section='C')
    assert 'C. SO SÁNH' in text and '20.00' in text
    assert 'gamma / Cao (high)' in text and '[42, 123, 2026]' in text
    assert 'E. PHÂN TÍCH' not in text and 'D. BỐN THÁCH THỨC' not in text
    with pytest.raises(ValueError, match='section'):
        render_terminal(tmp_path, section='invalid')


def test_package_requires_terminal_fallback_before_publication(tmp_path):
    from scripts.package_submission import verify_run
    with pytest.raises(FileNotFoundError, match='Ket_qua_terminal'):
        verify_run(tmp_path, tmp_path / 'results/runs/missing')


def test_terminal_commands_are_pinned_and_synthetic_input_is_labeled(tmp_path):
    from scripts.demo_terminal import render_terminal, demo_command
    raw = write_run(tmp_path)
    meta = json.loads((raw / 'metadata.json').read_text())
    meta['data_source'] = 'synthetic_demo_offline'
    (raw / 'metadata.json').write_text(json.dumps(meta))
    assert 'Synthetic data' in render_terminal(tmp_path)
    assert '--run "' in demo_command(tmp_path)
    assert tmp_path.as_posix() in demo_command(tmp_path)


def test_generated_demo_guide_uses_same_saved_run_and_terminal(tmp_path):
    from scripts.generate_demo_guide import generate_demo_guide
    from scripts.demo_terminal import demo_command
    write_run(tmp_path)
    generate_demo_guide(tmp_path)
    text = (tmp_path / 'report/Huong_dan_demo.md').read_text(encoding='utf-8')
    assert demo_command(tmp_path) + ' --section C' in text
    assert demo_command(tmp_path) + ' --scenario low' in text
    assert 'E[C]=20.00' in text and '321 bản ghi' in text
    assert 'streamlit run' not in text and 'localhost' not in text
    assert (tmp_path / 'report/Huong_dan_demo.docx').is_file()
