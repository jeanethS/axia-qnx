import json

import loop
from core.schemas import Finding, InspectionResult
from learn.audit import template_writer


class LessonAwareClient:
    """Fake del inspector: siempre ve Dent y solo ve otra clase si una lección del prompt la nombra."""

    def __init__(self, prompt):
        self.prompt = prompt

    def inspect(self, image_id):
        damages = ["Dent"] + [d for d in ("Cracked", "Scratch") if f"hay {d}" in self.prompt]
        findings = [Finding(part="Hood", damage=d, confidence=0.9, price_mxn=1000, price_source="propuesto")
                    for d in damages]
        return InspectionResult(image_id=image_id, findings=findings, discount_mxn=0)


def one_lesson_per_round(errors, standard, round_):
    """El auditor aprende una clase por ronda, para que cada generación tenga algo nuevo que aprender."""
    missed = sorted({e["damage"] for e in errors if e.get("type") == "missed"})
    return template_writer([e for e in errors if e.get("damage") == missed[0]], standard, round_) if missed else []


def make_world(tmp_path):
    labels = {f"d{i}.jpg": {"Dent", "Cracked", "Scratch"} for i in range(4)}
    labels |= {f"t{i}.jpg": {"Dent", "Cracked", "Scratch"} for i in range(3)}
    split = {"dev": sorted(i for i in labels if i.startswith("d")), "test": sorted(i for i in labels if i.startswith("t"))}
    v1 = tmp_path / "versions" / "v1"
    v1.mkdir(parents=True)
    (v1 / "prompt.md").write_text("Eres inspector.\n", encoding="utf-8")
    return loop.Config(root=tmp_path, labels=labels, split=split, price_rows=[], dev_n=4, test_n=3, rounds=1,
                       seeds=[0, 1], model="fake", max_tokens=100, client_factory=LessonAwareClient, run_tag="g",
                       writer=one_lesson_per_round, generations=2)


def read_test_lines(tmp_path):
    lines = []
    for path in sorted((tmp_path / "runs").glob("*.jsonl")):
        lines += [json.loads(l) for l in path.read_text().splitlines()]
    return [l for l in lines if l["split"] == "test" and l["ablation"] is None]


def test_v3_keeps_inherited_lessons(tmp_path):
    summary = loop.run(make_world(tmp_path))

    v2 = (tmp_path / "versions" / "v2" / "prompt.md").read_text()
    v3 = (tmp_path / "versions" / "v3" / "prompt.md").read_text()
    assert summary["lessons_by_generation"]["v2"] == ["L01"]
    assert summary["lessons_by_generation"]["v3"] == ["L01", "L02"]
    assert "[L01]" in v2 and "[L02]" not in v2
    assert "[L01]" in v3 and "[L02]" in v3
    assert summary["v1"]["macro_f1"] < summary["v2"]["macro_f1"] < summary["v3"]["macro_f1"]


def test_v3_adds_only_dev_evidence_lessons(tmp_path):
    cfg = make_world(tmp_path)
    loop.run(cfg)
    standard = json.loads((tmp_path / "versions" / "estandar-g.json").read_text())

    assert [l["round"] for l in standard["lessons"]] == [1, 2]
    for lesson in standard["lessons"]:
        assert set(lesson["evidence"]) <= set(cfg.split["dev"])


def test_all_generations_share_budget(tmp_path):
    loop.run(make_world(tmp_path))
    by_version = {}
    for l in read_test_lines(tmp_path):
        by_version.setdefault(l["version"], set()).add((l["task_id"], l["seed"]))

    assert set(by_version) == {"v1", "v2", "v3"}
    assert by_version["v1"] == by_version["v2"] == by_version["v3"]
    assert len(by_version["v1"]) == 3 * 2
