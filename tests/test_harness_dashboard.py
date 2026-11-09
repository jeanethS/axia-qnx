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
