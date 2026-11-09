import json

import loop
from core.schemas import Finding, InspectionResult


class ScriptedClient:
    """Fake del inspector: responde lo que diga el prompt y registra qué imágenes vio."""

    def __init__(self, prompt, seen):
        self.prompt, self.seen = prompt, seen

    def inspect(self, image_id):
        self.seen.append(image_id)
        damages = ["Dent", "Scratch"] if "[L" in self.prompt else ["Dent"]
        findings = [Finding(part="Hood", damage=d, confidence=0.9, price_mxn=1000, price_source="propuesto")
                    for d in damages]
        return InspectionResult(image_id=image_id, findings=findings, discount_mxn=0)


def make_world(tmp_path):
    labels = {f"d{i}.jpg": {"Dent", "Scratch"} for i in range(4)} | {f"t{i}.jpg": {"Dent", "Scratch"} for i in range(3)}
    split = {"dev": sorted(i for i in labels if i.startswith("d")), "test": sorted(i for i in labels if i.startswith("t"))}
    v1 = tmp_path / "versions" / "v1"
    v1.mkdir(parents=True)
    (v1 / "prompt.md").write_text("Eres inspector.\n", encoding="utf-8")
    seen = []
    cfg = loop.Config(root=tmp_path, labels=labels, split=split, price_rows=[], dev_n=4, test_n=3, rounds=1,
                      seeds=[0, 1], model="fake", max_tokens=100,
                      client_factory=lambda prompt: ScriptedClient(prompt, seen), run_tag="t")
    return cfg, seen


def read_runs(tmp_path):
    lines = []
    for path in sorted((tmp_path / "runs").glob("*.jsonl")):
        lines += [json.loads(l) for l in path.read_text().splitlines()]
    return lines


def test_runs_v1_and_v2_with_same_budget(tmp_path):
    cfg, _ = make_world(tmp_path)
    loop.run(cfg)
    test_lines = [l for l in read_runs(tmp_path) if l["split"] == "test" and l["ablation"] is None]
    by_version = {}
    for l in test_lines:
        by_version.setdefault(l["version"], set()).add((l["task_id"], l["seed"]))
    assert set(by_version) == {"v1", "v2"}
    assert by_version["v1"] == by_version["v2"] and len(by_version["v1"]) == 3 * 2
    assert all(l["human_intervention"] is None for l in test_lines)


def test_audit_receives_only_dev_ids(tmp_path, monkeypatch):
    cfg, _ = make_world(tmp_path)
    audited = []
    real_audit = loop.audit

    def spy(cases, *args, **kwargs):
        audited.extend(c["image_id"] for c in cases)
        return real_audit(cases, *args, **kwargs)

    monkeypatch.setattr(loop, "audit", spy)
    loop.run(cfg)
    assert audited and set(audited) <= set(cfg.split["dev"])


def test_writes_runs_for_every_seed(tmp_path):
    cfg, _ = make_world(tmp_path)
    loop.run(cfg)
    lines = read_runs(tmp_path)
    for version in ("v1", "v2"):
        seeds = {l["seed"] for l in lines if l["version"] == version and l["split"] == "test" and l["ablation"] is None}
        assert seeds == {0, 1}


def test_v2_learns_from_dev_errors(tmp_path):
    cfg, _ = make_world(tmp_path)
    summary = loop.run(cfg)
    assert summary["v1"]["macro_f1"] < summary["v2"]["macro_f1"]
    assert (tmp_path / "versions" / "v2" / "prompt.md").exists()
    assert summary["ablation"]["lesson"].startswith("L")


def test_pick_writer_uses_llm_only_when_asked(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test")
    assert loop.pick_writer("template", "m", 100) is loop.template_writer
    assert loop.pick_writer("llm", "m", 100) is not loop.template_writer
