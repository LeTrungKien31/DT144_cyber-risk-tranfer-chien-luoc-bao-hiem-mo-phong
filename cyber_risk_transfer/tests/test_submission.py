import json
from pathlib import Path
import pytest


def test_submission_allowlist_excludes_source_data_and_secrets(tmp_path):
    from scripts.package_submission import source_files, submission_files
    for name in ['src/model.py', 'scripts/run.py', 'docs/research.md', 'README.md',
                 'data/raw/ugransome.csv', 'data/processed/losses.csv', '.env',
                 'src/__pycache__/model.pyc', 'src/credentials.json', '.venv/secret.py',
                 'presentation/DT144_Cyber_Risk_Transfer_Final.pptx']:
        file = tmp_path / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(b'fixture')
    run = tmp_path / 'results/runs/test_run'
    run.mkdir(parents=True)
    (run / 'samples').mkdir()
    (run / 'samples/cell_0000.csv.gz').write_bytes(b'fixture')
    for name in ['data/raw/ugransome.csv', 'raw_results/copied_source.csv', '.env.local', 'token.txt']:
        file = run / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(b'secret or source fixture')
    files = submission_files(tmp_path, run)
    names = {p.relative_to(tmp_path).as_posix() for p in files}
    assert 'src/model.py' in names
    assert 'results/runs/test_run/samples/cell_0000.csv.gz' in names
    assert 'presentation/DT144_Cyber_Risk_Transfer_Final.pptx' in names
    assert not any(p.startswith(('data/', '.venv/')) or '.env' in p or 'credentials' in p or '__pycache__' in p for p in names)
    assert not any(name.endswith(('.env.local', 'token.txt', 'copied_source.csv', 'ugransome.csv')) for name in names)
    assert run / 'samples/cell_0000.csv.gz' not in source_files(tmp_path)


def test_submission_rejects_code_changed_after_run(tmp_path):
    from scripts.package_submission import source_hashes, verify_source_snapshot
    (tmp_path / 'src').mkdir()
    code = tmp_path / 'src/model.py'
    code.write_text('x = 1', encoding='utf-8')
    manifest = source_hashes(tmp_path)
    verify_source_snapshot(tmp_path, manifest)
    code.write_text('x = 2', encoding='utf-8')
    with pytest.raises(ValueError, match='Source changed'):
        verify_source_snapshot(tmp_path, manifest)


def test_presentation_verification_rejects_modified_deck(tmp_path):
    import hashlib
    from scripts.package_submission import verify_presentation
    presentation = tmp_path / 'presentation'
    presentation.mkdir()
    deck = presentation / 'DT144_Bao_ve.pptx'
    deck.write_bytes(b'original deck')
    source = tmp_path / 'metric.csv'
    source.write_bytes(b'metric,42')
    payload = {'sources_sha256': {'metric.csv': hashlib.sha256(source.read_bytes()).hexdigest()},
               'artifacts_sha256': {'DT144_Bao_ve.pptx': hashlib.sha256(deck.read_bytes()).hexdigest()}}
    (presentation / 'Nguon_so_lieu.json').write_text(json.dumps(payload), encoding='utf-8')
    verify_presentation(tmp_path)
    deck.write_bytes(b'modified deck')
    with pytest.raises(ValueError, match='Presentation artifact changed'):
        verify_presentation(tmp_path)


def test_report_uses_run_bound_manifest_and_rejects_hash_mismatch():
    from scripts.generate_report import manifest_for_report
    metadata = {'data_sha256': 'processed-A', 'input_manifest':
                {'processed_loss_sha256': 'processed-A', 'raw_sha256': 'raw-A', 'rows_raw': 100}}
    assert manifest_for_report(metadata)['raw_sha256'] == 'raw-A'
    metadata['data_sha256'] = 'processed-B'
    with pytest.raises(ValueError, match='manifest'):
        manifest_for_report(metadata)
