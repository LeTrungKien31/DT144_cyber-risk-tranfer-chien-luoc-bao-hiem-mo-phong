"""Verify one formal run and package an allowlisted submission without source CSV."""
from __future__ import annotations
import argparse
import hashlib
import json
import re
from pathlib import Path
import sys
from zipfile import ZipFile, ZIP_DEFLATED
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
import pandas as pd
from src.metrics import var, cvar

SOURCE_SUFFIXES = {'.py', '.yaml', '.yml', '.md', '.txt', '.ini', '.bat', '.sh'}
ROOT_FILES = {'AGENTS.md', 'README.md', 'DATASET_NOTICE.md', 'requirements.txt',
              'requirements-lock.txt', 'pytest.ini', '.gitignore', 'main.py',
              'dashboard.py', 'run_windows.bat', 'run_demo.bat', 'run_all.sh'}


def _safe_file(root, path):
    path.resolve().relative_to(root.resolve())
    return path.is_file() and not path.is_symlink() and not any(
        part in {'.venv', '__pycache__', '.git', '.pytest_cache'} or
        part.lower() in {'.env', 'kaggle.json', 'credentials.json', 'secrets.json'}
        for part in path.relative_to(root).parts)


def source_files(root):
    root = Path(root)
    candidates = [root / name for name in ROOT_FILES]
    for directory in ['src', 'scripts', 'tests', 'config', 'docs']:
        candidates.extend(p for p in (root / directory).rglob('*') if p.suffix in SOURCE_SUFFIXES)
    candidates.append(root / 'presentation/DT144_Cyber_Risk_Transfer_Final.pptx')
    return sorted({p for p in candidates if _safe_file(root, p)})


def source_hashes(root):
    return {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in source_files(root)}


def verify_source_snapshot(root, expected):
    if source_hashes(root) != expected:
        raise ValueError('Source changed after run; rerun pipeline before packaging')


def submission_files(root, run):
    root, run = Path(root), Path(run)
    run.resolve().relative_to((root / 'results/runs').resolve())
    allowed = {
        'environment.lock.txt', 'pipeline_log.json', 'source_manifest.json', 'logs/run.log',
        'report/report.docx', 'report/report.md', 'report/data_manifest.json',
        'report/demo_script.md', 'report/slides.pptx', 'presentation_build_log.json',
        'report/Huong_dan_demo.docx', 'report/Huong_dan_demo.md',
        'report/Ket_qua_terminal.txt',
    }
    allowed.update('raw_results/' + name for name in [
        'metadata.json', 'experiment_results.csv', 'seed_aggregation_ci95.csv',
        'paired_comparisons_ci95.csv', 'summary_baseline.csv', 'best_by_expected_cost.csv',
        'best_by_cvar95.csv', 'distribution_fit.csv', 'distribution_diagnostics.csv',
        'stability.csv', 'sensitivity_runs.csv', 'ablation_runs.csv', 'optimization_runs.csv',
        'optimization_best.csv', 'convergence_runs.csv', 'convergence_summary.csv',
        'paper_framework_mapping.csv', 'paper_framework_summary.json'])
    allowed.update('figures/' + name + '.png' for name in [
        'expected_cost', 'cvar95', 'residual_risk', 'expected_cost_ci95', 'cvar95_ci95',
        'gamma_high_cost_risk', 'sensitivity_parameters', 'ablation', 'convergence', 'framework_coverage',
        'framework_payout_tail', 'framework_incentives'])
    allowed.update('figures/eda/' + name + '.png' for name in [
        'loss_histogram', 'loss_log_histogram', 'loss_boxplot', 'distribution_fit',
        'family_distribution', 'threats_distribution', 'protocol_distribution'])
    allowed.update('presentation/' + name for name in [
        'DT144_Bao_ve.pptx', 'DT144_Bao_ve.pdf', 'Huong_dan_thuyet_trinh.docx',
        'Huong_dan_thuyet_trinh.md', 'Ket_qua_tung_seed.csv', 'Nguon_so_lieu.json', 'Tong_quan_slide.png'])
    artifacts = {p for p in run.rglob('*') if _safe_file(root, p) and (
        p.relative_to(run).as_posix() in allowed or
        re.fullmatch(r'samples/cell_\d{4}\.csv\.gz', p.relative_to(run).as_posix()) or
        re.fullmatch(r'presentation/slide_previews/slide_\d{2}\.png', p.relative_to(run).as_posix()))}
    return sorted(set(source_files(root)) | artifacts)


def verify_presentation(run):
    provenance = json.loads((run / 'presentation/Nguon_so_lieu.json').read_text(encoding='utf-8'))
    if not provenance.get('artifacts_sha256'):
        raise ValueError('Presentation artifact hashes missing; rebuild slides')
    for name, digest in provenance['sources_sha256'].items():
        file = run / name
        file.resolve().relative_to(run.resolve())
        if hashlib.sha256(file.read_bytes()).hexdigest() != digest:
            raise ValueError(f'Presentation source changed: {name}')
    for name, digest in provenance['artifacts_sha256'].items():
        file = run / 'presentation' / name
        file.resolve().relative_to((run / 'presentation').resolve())
        if hashlib.sha256(file.read_bytes()).hexdigest() != digest:
            raise ValueError(f'Presentation artifact changed: {name}')
    return provenance


def verify_run(root, run):
    """Recompute saved cell metrics, financial identities and presentation hashes."""
    raw = run / 'raw_results'
    required = ['report/Ket_qua_terminal.txt', 'environment.lock.txt', 'pipeline_log.json', 'source_manifest.json',
                'report/report.docx', 'report/report.md', 'report/data_manifest.json',
                'report/Huong_dan_demo.docx', 'report/Huong_dan_demo.md',
                'figures/framework_coverage.png', 'figures/framework_payout_tail.png', 'figures/framework_incentives.png',
                'presentation/DT144_Bao_ve.pptx', 'presentation/Huong_dan_thuyet_trinh.docx',
                'presentation/Nguon_so_lieu.json']
    required += ['raw_results/' + name for name in ['metadata.json', 'experiment_results.csv',
        'seed_aggregation_ci95.csv', 'paired_comparisons_ci95.csv', 'sensitivity_runs.csv',
        'ablation_runs.csv', 'optimization_runs.csv', 'optimization_best.csv',
        'convergence_runs.csv', 'convergence_summary.csv', 'paper_framework_mapping.csv', 'paper_framework_summary.json']]
    for name in required:
        if not (run / name).is_file():
            raise FileNotFoundError(run / name)
    verify_source_snapshot(root, json.loads((run / 'source_manifest.json').read_text(encoding='utf-8')))
    meta = json.loads((raw / 'metadata.json').read_text(encoding='utf-8'))
    cfg = meta['config']
    seeds = cfg['experiment']['seeds']
    if len(set(seeds)) < 3 or set(seeds) & set(cfg['optimization']['evaluation_seeds']):
        raise ValueError('Formal run needs >=3 seeds and separate optimization evaluation seeds')
    frame = pd.read_csv(raw / 'experiment_results.csv')
    if frame.duplicated(['model', 'scenario', 'strategy', 'seed']).any():
        raise ValueError('Duplicate formal experiment cells')
    expected_cells = frame.model.nunique() * len(cfg['scenarios']) * len(cfg['strategies']) * len(seeds)
    if len(frame) != expected_cells or frame.model.nunique() < 2:
        raise ValueError('Incomplete formal experiment matrix')
    for _, group in frame.groupby(['model', 'scenario', 'strategy']):
        if set(group.seed) != set(seeds):
            raise ValueError('Missing configured seeds')
    for row in frame.itertuples():
        path = run / row.sample_file
        path.resolve().relative_to((run / 'samples').resolve())
        sample = pd.read_csv(path)
        if len(sample) != cfg['experiment']['n_simulations'] or not np.isfinite(sample).all().all():
            raise ValueError(f'Invalid samples: {path}')
        np.testing.assert_allclose(sample.gross_loss, sample.retained_loss + sample.payout)
        np.testing.assert_allclose(sample.total_cost, sample.retained_loss + row.control_cost + row.effective_premium)
        for name, value in [('expected_cost', sample.total_cost.mean()),
                            ('var95', var(sample.total_cost, .95)), ('cvar95', cvar(sample.total_cost, .95)),
                            ('var99', var(sample.total_cost, .99)), ('cvar99', cvar(sample.total_cost, .99))]:
            if not np.isclose(value, getattr(row, name)):
                raise ValueError(f'Saved metric mismatch: {row.sample_file} / {name}')
    opt = pd.read_csv(raw / 'optimization_best.csv')
    if (opt.fixed_cost > opt.budget + 1e-8).any():
        raise ValueError('Optimizer violates fixed-cost budget')
    log = json.loads((run / 'pipeline_log.json').read_text(encoding='utf-8'))
    if len(log['steps']) < 8 or any(x['exit_code'] for x in log['steps']):
        raise ValueError('Pipeline has not passed all stages')
    provenance = verify_presentation(run)
    return dict(run_id=meta['experiment_id'], cells=len(frame), seeds=seeds,
                sample_rows=len(frame)*cfg['experiment']['n_simulations'],
                slides=provenance['slides'], pipeline_seconds=log['elapsed_seconds'],
                source_data_included=False,
                limitations=['Snapshot download date/version/license unverified; source CSV excluded.',
                             'USD proxy includes derived/synthetic signatures, not independent claims.',
                             'Word/PowerPoint native pagination/rendering and author details need human review.'])


def package_submission(root, run, destination):
    root, run, destination = Path(root), Path(run), Path(destination)
    run.resolve().relative_to((root / 'results/runs').resolve())
    if destination.exists():
        raise FileExistsError(destination)
    summary = verify_run(root, run)
    files = submission_files(root, run)
    manifest = {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    # Source data are deliberately absent until the actual local snapshot terms are verified.
    instructions = (
        '# DT144 — gói bàn giao\n\n'
        'Đọc README.md và docs/assignment_alignment.md trước khi chạy.\n'
        f"Run dùng trong gói: {run.name}.\n"
        f"Báo cáo và slide: {run.relative_to(root).as_posix()}/report và /presentation.\n\n"
        'Không kèm data/raw hoặc data/processed CSV vì terms snapshot chưa xác minh. '
        'Người tái lập tự tải Kaggle snapshot theo DATASET_NOTICE.md, đối chiếu SHA-256 '
        'trong report/data_manifest.json rồi chạy run_windows.bat. '
        'Samples trong run là kết quả Monte Carlo, không phải bản phân phối lại dữ liệu nguồn.\n\n'
        'Cần người thực hiện: bổ sung tên nhóm/lớp/giảng viên, xác minh version/ngày tải/license, '
        'kiểm tra 20–30 trang và hiển thị slide trong Word/PowerPoint; quay demo nếu giảng viên yêu cầu. '
        'Không khẳng định dữ liệu là claims độc lập hoặc tái lập chính xác kết quả số của paper.\n'
    )
    destination.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(destination, 'x', ZIP_DEFLATED) as archive:
        for path in files:
            archive.write(path, path.relative_to(root).as_posix())
        archive.writestr('results/latest.json', json.dumps({'path': run.relative_to(root).as_posix()}))
        archive.writestr('README_SUBMISSION.md', instructions)
        archive.writestr('SUBMISSION_MANIFEST.json', json.dumps({'summary': summary, 'sha256': manifest},
                                                               indent=2, ensure_ascii=False))
    with ZipFile(destination) as archive:
        if archive.testzip() is not None:
            raise ValueError('Corrupt submission archive')
        for name, digest in manifest.items():
            if hashlib.sha256(archive.read(name)).hexdigest() != digest:
                raise ValueError(f'Archive hash mismatch: {name}')
    print(json.dumps({'package': str(destination), 'bytes': destination.stat().st_size,
                      'verified_files': len(manifest), **summary}, indent=2, ensure_ascii=False))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--run', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    package_submission(ROOT, args.run, args.out)
