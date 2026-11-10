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


def with_val(cfg):
    cfg.dev_n, cfg.val_n = 2, 2
    return sorted(cfg.split["dev"])[2:]


def test_gate_promotes_better_candidate(tmp_path):
    cfg, _ = make_world(tmp_path)
    with_val(cfg)
    summary = loop.run(cfg)
    gate = summary["gate"]
    assert gate["val_n"] == 2 and gate["delta"] > 0 and gate["promoted"] is True
    champion = json.loads((tmp_path / "versions" / "champion-t.json").read_text())
    assert champion["champion"] == "v2"


def result(image_id, damages, gold):
    findings = [Finding(part="Hood", damage=d, confidence=0.9, price_mxn=1000, price_source="propuesto")
                for d in damages]
    priced = InspectionResult(image_id=image_id, findings=findings, discount_mxn=0)
    return (priced, priced, set(gold), False)


def test_gate_rejects_candidate_within_noise():
    gold = {"Dent", "Scratch"}
    champ = [result(f"i{n}", ["Dent"], gold) for n in range(4)]
    # gana en una imagen, pierde en otra, empata en dos: media 0, no supera el ruido
    mixed = [result("i0", ["Dent", "Scratch"], gold), result("i1", [], gold),
             result("i2", ["Dent"], gold), result("i3", ["Dent"], gold)]
    gate = loop.paired_gate(champ, mixed)
    assert gate["promoted"] is False
    # gana en una sola de cuatro: la media es positiva pero cabe dentro de 2 errores estándar
    lucky = [result("i0", ["Dent", "Scratch"], gold)] + champ[1:]
    gate = loop.paired_gate(champ, lucky)
    assert gate["delta"] > 0 and gate["promoted"] is False
    assert loop.paired_gate(champ, champ)["promoted"] is False


def test_gate_averages_repeats_of_the_same_image():
    gold = {"Dent", "Scratch"}
    champ = [result("i0", ["Dent"], gold)] * 3 + [result("i1", ["Dent"], gold)] * 3
    cand = [result("i0", ["Dent", "Scratch"], gold)] * 3 + [result("i1", ["Dent"], gold)] * 3
    assert loop.paired_gate(champ, cand)["images"] == 2


def test_auditor_never_sees_val_ids(tmp_path, monkeypatch):
    cfg, _ = make_world(tmp_path)
    val_ids = with_val(cfg)
    audited = []
    real_audit = loop.audit

    def spy(cases, *args, **kwargs):
        audited.extend(c["image_id"] for c in cases)
        return real_audit(cases, *args, **kwargs)

    monkeypatch.setattr(loop, "audit", spy)
    loop.run(cfg)
    assert audited and not set(audited) & set(val_ids)
    val_lines = [l for l in read_runs(tmp_path) if l["run_id"].endswith("-val")]
    assert {l["task_id"] for l in val_lines} == set(val_ids)
    assert {l["version"] for l in val_lines} == {"v1", "v2"}
    assert not {l["task_id"] for l in val_lines} & set(cfg.split["test"])


def test_gate_is_off_by_default(tmp_path):
    cfg, _ = make_world(tmp_path)
    summary = loop.run(cfg)
    assert "gate" not in summary
    assert not any(l["run_id"].endswith("-val") for l in read_runs(tmp_path))


class FlakyClient(ScriptedClient):
    def inspect(self, image_id):
        if image_id == "t1.jpg":
            raise TimeoutError("sin respuesta")
        return super().inspect(image_id)


def test_failed_inspection_is_recorded_as_error(tmp_path):
    cfg, seen = make_world(tmp_path)
    cfg.client_factory = lambda prompt: FlakyClient(prompt, seen)
    summary = loop.run(cfg)
    assert summary["v1"]["errors"] == 2 and summary["v2"]["errors"] == 2  # t1.jpg en las 2 repeticiones
    errors = [json.loads(l) for l in (tmp_path / "runs" / "errors" / "t-v1-test.jsonl").read_text().splitlines()]
    assert [(e["task_id"], e["seed"], e["error_type"]) for e in errors] == [("t1.jpg", 0, "TimeoutError"),
                                                                           ("t1.jpg", 1, "TimeoutError")]
    failed = [l for l in read_runs(tmp_path) if l["run_id"] == "t-v1-test" and l["task_id"] == "t1.jpg"]
    assert len(failed) == 2 and all(l["predicted"] == [] for l in failed)


class SeededClient(ScriptedClient):
    last_tokens = 7

    def set_seed(self, seed):
        self.seen.append(("seed", seed))


def test_loop_passes_seed_and_tokens(tmp_path):
    cfg, seen = make_world(tmp_path)
    cfg.client_factory = lambda prompt: SeededClient(prompt, seen)
    loop.run(cfg)
    assert {s for s in seen if isinstance(s, tuple)} == {("seed", 0), ("seed", 1)}
    assert all(l["tokens"] == 7 for l in read_runs(tmp_path))


class SameClient(ScriptedClient):
    def inspect(self, image_id):
        self.prompt = ""  # las lecciones no cambian la respuesta: v2 empata con v1
        return super().inspect(image_id)


def test_rejected_candidate_keeps_v1_as_champion(tmp_path):
    cfg, seen = make_world(tmp_path)
    with_val(cfg)
    cfg.client_factory = lambda prompt: SameClient(prompt, seen)
    summary = loop.run(cfg)
    assert summary["gate"]["promoted"] is False
    champion = json.loads((tmp_path / "versions" / "champion-t.json").read_text())
    assert champion["champion"] == "v1"


def test_gate_compares_last_generation_against_v1(tmp_path):
    cfg, _ = make_world(tmp_path)
    with_val(cfg)
    cfg.generations = 2
    summary = loop.run(cfg)
    assert summary["gate"]["candidate"] == "v3"
    val_versions = {l["version"] for l in read_runs(tmp_path) if l["run_id"].endswith("-val")}
    assert val_versions == {"v1", "v3"}
    assert json.loads((tmp_path / "versions" / "champion-t.json").read_text())["champion"] == "v3"
