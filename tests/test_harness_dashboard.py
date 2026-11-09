import importlib.util
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("dash", ROOT / ".uak/bin/lib/dash.py")
dash = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dash)


def test_agent_profiles_show_live_summary_without_creating_claims(tmp_path):
    agents = tmp_path / "meta/agents"
    profiles = tmp_path / "meta/profiles"
    agents.mkdir(parents=True)
    profiles.mkdir(parents=True)
    for i in range(1, 5):
        (agents / f"agent-{i}.md").write_text("Updated: 100\n", encoding="utf-8")
    for i in range(1, 4):
        (profiles / f"agent-agent-{i}.md").write_text(
            f"# Profile\n## Live summary\n- Done: done {i}\n- Next: next {i}\n"
            f"- Failing: <failure {i}>\n## History\n- Next: old\n", encoding="utf-8"
        )
    result = {a["name"]: a for a in dash.build(tmp_path, "", "repo")["agents"]}
    for i in range(1, 4):
        agent = result[f"agent-{i}"]
        assert agent.get("summary", {}) == {"Done": f"done {i}", "Next": f"next {i}", "Failing": f"<failure {i}>"}
        assert agent["tasks"] == []
    assert result["agent-4"]["summary"] == {}
    assert result["agent-4"]["tasks"] == []


def test_main_evidence_preserves_formal_states(tmp_path):
    import json
    import subprocess

    def git(*args):
        return subprocess.run(['git', *args], cwd=tmp_path, check=True, capture_output=True, text=True).stdout.strip()

    git('init', '-q')
    git('config', 'user.email', 'test@example.com')
    git('config', 'user.name', 'Test')
    (tmp_path / 'file').write_text('base')
    git('add', 'file')
    git('commit', '-qm', 'base')
    sha = git('rev-parse', 'HEAD')
    git('update-ref', 'refs/uak/dash-base', sha)
    (tmp_path / 'tasks').mkdir()
    (tmp_path / 'tasks/HACK-004.md').write_text('ID: HACK-004\nState: CLAIMED\n')
    backlog = '## HACK-004 Task\n## HACK-009 Task\n'
    manifest = {'repo': 'owner/repo', 'verified_at': '2026-11-09', 'implementations': {
        'HACK-004': {'pr': 14, 'url': 'https://github.com/owner/repo/pull/14', 'sha': sha},
        'HACK-009': {'pr': 21, 'url': 'https://github.com/owner/repo/pull/21', 'sha': '0' * 40},
    }}
    result = dash.build(tmp_path, backlog, 'repo', dash.main_implementations(tmp_path, json.dumps(manifest)))
    tasks = {task['id']: task for task in result['tasks']}
    assert tasks['HACK-004']['state'] == 'CLAIMED'
    assert tasks['HACK-009']['state'] == 'AVAILABLE'
    assert set(result['main_implementations']) == {'HACK-004'}
    assert result['main_implementations']['HACK-004']['pr'] == 14
    assert dash.main_implementations(tmp_path, '') == {}
