import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_missing_artifact_is_reported(tmp_path):
    manifest = tmp_path / 'release.json'
    manifest.write_text(json.dumps({'files': {'prompt_v2': {'path': 'missing.md', 'sha256': None}}}))
    out = tmp_path / 'out'
    result = subprocess.run([sys.executable, str(ROOT / 'scripts/release.py'), '--manifest', str(manifest), '--out', str(out)], capture_output=True)
    assert result.returncode != 0
    evidence = json.loads((out / 'evidencia.json').read_text())
    assert any('prompt_v2' in error for error in evidence['failures'])
