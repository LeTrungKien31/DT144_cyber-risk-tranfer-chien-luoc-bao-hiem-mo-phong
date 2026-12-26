from pathlib import Path
from datetime import datetime, timezone
from uuid import uuid4
import json


def new_run_directory(root):
    return Path(root) / 'results' / 'runs' / (datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '_' + uuid4().hex[:8])


def latest_run_directory(root):
    root = Path(root)
    pointer = root / 'results/latest.json'
    if not pointer.exists():
        return root / 'results'
    path = (root / json.loads(pointer.read_text(encoding='utf-8'))['path']).resolve()
    if not path.is_relative_to((root / 'results').resolve()):
        raise ValueError('Latest run path must stay inside results/')
    return path
