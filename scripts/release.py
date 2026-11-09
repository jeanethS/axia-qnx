"""Build an offline report from explicitly pinned recorded runs."""
import argparse
import ast
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from demo.report import build_summary, pitch_table, render_html


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--manifest', required=True)
    parser.add_argument('--out', required=True)
    args = parser.parse_args()
    manifest_path = Path(args.manifest).resolve()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    for name in ('summary.json', 'report.html', 'pitch.md'):
        (out / name).unlink(missing_ok=True)
    evidence = {'script_sha256': digest(Path(__file__)), 'inputs': {}, 'counts': {}, 'failures': [], 'limitations': ['Historical oai-tpl and oai-llm runs lack recorded model and prompt provenance; current configuration cannot prove historical inference settings.', 'Preserved successor artifacts and recorded results verify archived evidence, not reproducibility of inference.']}
    try:
        evidence['git_version'] = subprocess.check_output(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'], text=True).strip()
        evidence['manifest_sha256'] = digest(manifest_path)
        manifest = json.loads(manifest_path.read_text())
        tags = [exp['tag'] for exp in manifest.get('experiments', [])]
        if tags and tags != ['oai-tpl', 'oai-llm', 'g54mini-cal']:
            raise ValueError('unexpected experiment selection')
        for tag in tags:
            for name in ('summary.json', 'report.html', 'pitch.md'):
                (out / tag / name).unlink(missing_ok=True)
        files = {}
        for name, spec in manifest['files'].items():
            path = manifest_path.parent / spec['path']
            if not path.is_file():
                evidence['failures'].append(f'artifact missing: {name}: {spec["path"]}')
                continue
            actual = digest(path)
            evidence['inputs'][name] = {'path': spec['path'], 'sha256': actual}
            if not spec['sha256'] or actual != spec['sha256']:
                evidence['failures'].append(f'hash mismatch: {name}')
            files[name] = path
        if evidence['failures']:
            raise ValueError('input validation failed')
        config_tree = ast.parse(files['config'].read_text())
        config = {node.targets[0].id: ast.literal_eval(node.value) for node in config_tree.body if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)}
        config['SEEDS'] = list(config['SEEDS'])
        if config != manifest['protocol']:
            raise ValueError('evaluation configuration differs from protocol')
        split = json.loads(files['split'].read_text())
        labels = {row['image_id']: sorted(row['labels']) for row in map(json.loads, files['labels'].read_text().splitlines())}
        cohorts = []
        gold = {}
        staged = {}
        evidence['experiments'] = {}
        for exp in manifest['experiments']:
            groups = []
            staged[exp['tag']] = {}
            evidence['experiments'][exp['tag']] = {'provenance': exp['provenance'], 'standard': exp['standard'], 'artifacts': exp.get('artifacts', [])}
            for name in [exp['standard'], *exp.get('artifacts', [])]:
                if name not in files:
                    raise ValueError(f'artifact missing: {name}')
            for entry in exp['runs']:
                rows = [json.loads(line) for line in files[entry['file']].read_text().splitlines()]
                pairs = set()
                for row in rows:
                    pair = (row['task_id'], row['seed'])
                    if pair in pairs or row['run_id'] != entry['run_id'] or row['version'] != entry['version'] or row['ablation'] != entry['ablation'] or row['split'] != 'test':
                        raise ValueError(f'invalid or duplicate row: {entry["file"]} {pair}')
                    if row['task_id'] not in split['test'] or sorted(row['expected']) != labels[row['task_id']]:
                        raise ValueError(f'gold or split mismatch: {entry["file"]} {pair}')
                    pairs.add(pair)
                    gold[row['task_id']] = sorted(row['expected'])
                ids = {task for task, seed in pairs}
                if len(ids) != manifest['test_images'] or pairs != {(task, seed) for task in ids for seed in config['SEEDS']}:
                    raise ValueError(f'incomplete rows: {entry["file"]}')
                groups.append(pairs)
                staged[exp['tag']][entry['run_id'] + '.jsonl'] = rows
                evidence['counts'][entry['file']] = len(rows)
            if len(groups) != 3 or any(group != groups[0] for group in groups[1:]):
                raise ValueError(f'cohort mismatch: {exp["tag"]}')
            cohorts.append(groups[0])
        if len(cohorts) != 3 or cohorts[0] != cohorts[1]:
            raise ValueError('experiment cohorts differ')
        ids = sorted({task for cohort in cohorts for task, seed in cohort})
        base = [json.loads(line) for line in files['baseline'].read_text().splitlines()]
        selected = [row for row in base if row['task_id'] in ids]
        if len(selected) != len(ids) or {row['task_id'] for row in selected} != set(ids):
            raise ValueError('baseline coverage or duplicates')
        for row in selected:
            if row['split'] != 'test' or row['version'] != 'baseline' or row['ablation'] is not None or sorted(row['expected']) != gold[row['task_id']]:
                raise ValueError('baseline gold or split mismatch')
        for exp, cohort in zip(manifest['experiments'], cohorts):
            cohort_ids = {task for task, seed in cohort}
            staged[exp['tag']]['baseline-constante.jsonl'] = [row for row in selected if row['task_id'] in cohort_ids]
        evidence['counts']['baseline'] = len(selected)
        evidence['task_ids'] = ids
        for exp in manifest['experiments']:
            with tempfile.TemporaryDirectory() as directory:
                for name, rows in staged[exp['tag']].items():
                    rows.sort(key=lambda row: (row['task_id'], row['seed']))
                    (Path(directory) / name).write_text(''.join(json.dumps(row, ensure_ascii=False, sort_keys=True) + '\n' for row in rows))
                summary = build_summary(directory, files[exp['standard']])
                summary['generated_at'] = manifest['as_of']
                target = out / exp['tag']
                target.mkdir(parents=True, exist_ok=True)
                (target / 'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2) + '\n')
                (target / 'report.html').write_text(render_html(summary))
                (target / 'pitch.md').write_text(pitch_table(summary))
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
        if str(exc) != 'input validation failed':
            evidence['failures'].append(str(exc))
    (out / 'evidencia.json').write_text(json.dumps(evidence, ensure_ascii=False, indent=2, sort_keys=True) + '\n')
    if evidence['failures']:
        print('\n'.join(evidence['failures']), file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
