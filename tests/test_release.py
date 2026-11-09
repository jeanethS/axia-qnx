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


def test_complete_inputs_are_repeatable_and_missing_rows_fail(tmp_path):
    import hashlib
    import shutil

    manifest = json.loads((ROOT / 'release.json').read_text())
    for spec in manifest['files'].values():
        target = tmp_path / spec['path']
        target.parent.mkdir(parents=True, exist_ok=True)
        source = ROOT / spec['path']
        if source.is_file():
            shutil.copyfile(source, target)
        else:
            target.write_text('fixture prompt')
        spec['sha256'] = hashlib.sha256(target.read_bytes()).hexdigest()
    path = tmp_path / 'release.json'
    path.write_text(json.dumps(manifest))
    outputs = []
    for name in ('first', 'second'):
        out = tmp_path / name
        result = subprocess.run([sys.executable, str(ROOT / 'scripts/release.py'), '--manifest', str(path), '--out', str(out)], capture_output=True, text=True)
        assert result.returncode == 0, result.stderr
        outputs.append({str(f.relative_to(out)): f.read_bytes() for f in out.rglob('*') if f.is_file()})
    assert outputs[0] == outputs[1]
    evidence = json.loads(outputs[0]['evidencia.json'])
    assert evidence['experiments']['oai-tpl']['artifacts'] == []
    assert evidence['experiments']['oai-llm']['artifacts'] == []
    assert 'g54_prompt' in evidence['experiments']['g54mini-cal']['artifacts']
    assert all(f'{tag}/report.html' in outputs[0] for tag in ('oai-tpl', 'oai-llm', 'g54mini-cal'))
    spec = manifest['files'][manifest['experiments'][0]['runs'][0]['file']]
    run = tmp_path / spec['path']
    run.write_text('\n'.join(run.read_text().splitlines()[1:]) + '\n')
    spec['sha256'] = hashlib.sha256(run.read_bytes()).hexdigest()
    path.write_text(json.dumps(manifest))
    result = subprocess.run([sys.executable, str(ROOT / 'scripts/release.py'), '--manifest', str(path), '--out', str(tmp_path / 'incomplete')], capture_output=True, text=True)
    assert result.returncode != 0
    assert 'incomplete rows' in result.stderr
