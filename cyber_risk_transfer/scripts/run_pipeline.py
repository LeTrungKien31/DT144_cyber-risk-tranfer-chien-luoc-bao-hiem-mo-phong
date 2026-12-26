"""Run the local raw-data workflow and publish a pointer only after success."""
from pathlib import Path
import json
import subprocess
import sys
import time
import shutil
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.artifacts import new_run_directory
from src.data import sha256_file
from scripts.package_submission import source_hashes


def main():
    raw = ROOT / 'data/raw/ugransome.csv'
    if not raw.is_file():
        raise FileNotFoundError(f'Place your existing Kaggle snapshot at {raw}')
    out = new_run_directory(ROOT)
    digest = sha256_file(raw)
    started = time.perf_counter()
    snapshot = source_hashes(ROOT)
    steps = [
        ['scripts/validate_data.py'], ['scripts/prepare_data.py'],
        ['-m', 'pytest'],
        ['main.py', '--data', 'data/processed/losses.csv', '--out', str(out)],
        ['scripts/eda.py', '--out', str(out)],
        ['scripts/run_studies.py', '--out', str(out)],
        ['scripts/generate_dashboard.py', '--out', str(out)],
        ['scripts/generate_report.py', '--out', str(out)],
        ['scripts/demo_terminal.py', '--run', str(out), '--save', str(out / 'report/Ket_qua_terminal.txt')],
    ]
    logs = []
    try:
        for index, step in enumerate(steps, 1):
            print(f'[{index}/{len(steps)}] ' + ' '.join(step), flush=True)
            result = subprocess.run([sys.executable, *step], cwd=ROOT, capture_output=True,
                                    text=True, encoding='utf-8', errors='replace')
            logs.append({'command': step, 'exit_code': result.returncode, 'output': result.stdout + result.stderr})
            print(result.stdout, flush=True)
            if result.returncode:
                print(result.stderr, flush=True)
                raise RuntimeError(f'Step failed: {step}')
            if step[0] == 'main.py':
                freeze = subprocess.run([sys.executable, '-m', 'pip', 'freeze'], capture_output=True, text=True, check=True)
                (out / 'environment.lock.txt').write_text(freeze.stdout, encoding='utf-8')
        if sha256_file(raw) != digest:
            raise RuntimeError('Raw input changed during pipeline')
    finally:
        out.mkdir(parents=True, exist_ok=True)
        (out / 'pipeline_log.json').write_text(json.dumps({'steps': logs, 'raw_sha256': digest,
            'elapsed_seconds': time.perf_counter() - started}, indent=2, ensure_ascii=False), encoding='utf-8')
        (out / 'source_manifest.json').write_text(json.dumps(snapshot, indent=2), encoding='utf-8')
    # Numerical pipeline log is finalized before slides bind its checksum.
    # Delivery commands have a separate log so they cannot invalidate slide provenance.
    delivery = []
    for command in [
        ['scripts/build_presentation.py', '--run', str(out), '--out', str(out / 'presentation')],
        ['scripts/package_submission.py', '--run', str(out), '--out', str(ROOT / 'releases' / ('DT144_' + out.name + '.zip'))],
    ]:
        result = subprocess.run([sys.executable, *command], cwd=ROOT, capture_output=True,
                                text=True, encoding='utf-8', errors='replace')
        delivery.append({'command': command, 'exit_code': result.returncode, 'output': result.stdout + result.stderr})
        (out / 'delivery_log.json').write_text(json.dumps(delivery, indent=2, ensure_ascii=False), encoding='utf-8')
        print(result.stdout, flush=True)
        if result.returncode:
            print(result.stderr, flush=True)
            raise RuntimeError(f'Delivery failed: {command}')
        if command[0] == 'scripts/build_presentation.py':
            shutil.copyfile(out / 'presentation/DT144_Bao_ve.pptx', out / 'report/slides.pptx')
            (out / 'presentation_build_log.json').write_text(json.dumps(delivery, indent=2, ensure_ascii=False), encoding='utf-8')
    (ROOT / 'results/latest.json').write_text(json.dumps({'path': out.relative_to(ROOT).as_posix()}, indent=2), encoding='utf-8')
    print(f'Run saved: {out}\nDemo terminal: .\\run_demo.bat\nTranscript: {out / "report/Ket_qua_terminal.txt"}')


if __name__ == '__main__':
    main()
