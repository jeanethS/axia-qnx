import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("demo_report", ROOT / "demo" / "report.py")
report = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(report)


def line(task, version, seed, f1, split="test", ablation=None, success=None, intervention=None, **extra):
    row = {
        "run_id": f"r-{version}-{ablation or 'full'}-s{seed}",
        "task_id": task,
        "split": split,
        "version": version,
        "ablation": ablation,
        "seed": seed,
        "macro_f1": f1,
        "success": f1 >= 0.6 if success is None else success,
        "price_mae_mxn": None,
        "tokens": 1000,
        "cost_usd": 0.002,
        "duration_s": 2.0,
        "human_intervention": intervention,
    }
    row.update(extra)
    return row


def write_runs(tmp_path, rows):
    runs = tmp_path / "runs"
    runs.mkdir()
    by_run = {}
    for r in rows:
        by_run.setdefault(r["run_id"], []).append(r)
    for run_id, items in by_run.items():
        (runs / f"{run_id}.jsonl").write_text("".join(json.dumps(i) + "\n" for i in items), encoding="utf-8")
    return runs


def by_version(summary, version):
    return next(v for v in summary["versions"] if v["version"] == version)


def test_aggregates_mean_and_range_per_version(tmp_path):
    rows = []
    # v1: seed means 0.2, 0.4, 0.6 -> mean 0.4, range 0.2..0.6
    for seed, (a, b) in enumerate([(0.0, 0.4), (0.4, 0.4), (0.6, 0.6)]):
        rows += [line("img_a", "v1", seed, a), line("img_b", "v1", seed, b)]
    for seed in range(3):
        rows += [line("img_a", "v2", seed, 0.8), line("img_b", "v2", seed, 1.0)]
    summary = report.build_summary(write_runs(tmp_path, rows), tmp_path / "none.json")

    v1, v2 = by_version(summary, "v1"), by_version(summary, "v2")
    assert [v["version"] for v in summary["versions"]] == ["v1", "v2"]
    assert v1["macro_f1"]["mean"] == pytest.approx(0.4)
    assert v1["macro_f1"]["min"] == pytest.approx(0.2)
    assert v1["macro_f1"]["max"] == pytest.approx(0.6)
    assert v1["seeds"] == 3 and v1["images"] == 2
    assert v2["macro_f1"]["mean"] == pytest.approx(0.9)
    assert v2["macro_f1"]["min"] == v2["macro_f1"]["max"] == pytest.approx(0.9)


def test_shows_ablation_delta(tmp_path):
    rows = []
    for seed in range(3):
        rows += [line("img_a", "v2", seed, 0.9), line("img_b", "v2", seed, 0.7)]
        rows += [line("img_a", "v2", seed, 0.5, ablation="L07"), line("img_b", "v2", seed, 0.7, ablation="L07")]
    summary = report.build_summary(write_runs(tmp_path, rows), tmp_path / "none.json")

    assert len(summary["ablations"]) == 1
    ab = summary["ablations"][0]
    assert ab["lesson"] == "L07" and ab["version"] == "v2"
    assert ab["full"] == pytest.approx(0.8)
    assert ab["ablated"] == pytest.approx(0.6)
    assert ab["delta"] == pytest.approx(-0.2)
    # ablated runs never count toward the version headline
    assert by_version(summary, "v2")["macro_f1"]["mean"] == pytest.approx(0.8)


def test_ignores_dev_rows_in_headline(tmp_path):
    rows = [line("img_a", "v1", 0, 0.5), line("img_dev", "v1", 0, 1.0, split="dev"), line("img_dev2", "v1", 0, 1.0, split="dev")]
    summary = report.build_summary(write_runs(tmp_path, rows), tmp_path / "none.json")

    v1 = by_version(summary, "v1")
    assert v1["macro_f1"]["mean"] == pytest.approx(0.5)
    assert v1["images"] == 1
    assert summary["dev_lines"] == 2
    assert all(c["task_id"] != "img_dev" for c in ([summary["demo_case"]] if summary["demo_case"] else []))


def test_lists_human_interventions(tmp_path):
    rows = [
        line("img_a", "v1", 0, 0.5),
        line("img_a", "v2", 0, 0.9, intervention="Jeaneth reinició la corrida tras un timeout de la API"),
        line("img_b", "v2", 0, 0.9, intervention="Jeaneth reinició la corrida tras un timeout de la API"),
    ]
    summary = report.build_summary(write_runs(tmp_path, rows), tmp_path / "none.json")

    assert summary["interventions"] == [
        {"version": "v2", "run_id": "r-v2-full-s0", "what": "Jeaneth reinició la corrida tras un timeout de la API", "lines": 2}
    ]


def test_picks_demo_case_where_successor_fixes_failure(tmp_path):
    rows = []
    for seed in range(3):
        rows += [
            line("img_fixed", "v1", seed, 0.0, expected=["Cracked"], predicted=[]),
            line("img_fixed", "v2", seed, 1.0, expected=["Cracked"], predicted=["Cracked"]),
            line("img_same", "v1", seed, 1.0, expected=["Dent"], predicted=["Dent"]),
            line("img_same", "v2", seed, 1.0, expected=["Dent"], predicted=["Dent"]),
        ]
    summary = report.build_summary(write_runs(tmp_path, rows), tmp_path / "none.json")

    case = summary["demo_case"]
    assert case["task_id"] == "img_fixed"
    assert case["before"]["version"] == "v1" and case["after"]["version"] == "v2"
    assert case["before"]["missed"] == ["Cracked"] and case["after"]["missed"] == []
    assert by_version(summary, "v1")["recall_by_class"]["Cracked"] == pytest.approx(0.0)
    assert by_version(summary, "v2")["recall_by_class"]["Cracked"] == pytest.approx(1.0)


def test_reads_lessons_from_standard(tmp_path):
    standard = tmp_path / "estandar.json"
    lesson = {"id": "L07", "when": "faro con reflejo", "then": "buscar grietas finas", "evidence": ["dmg_0031"], "round": 1, "kind": "detect"}
    standard.write_text(json.dumps({"lessons": [lesson]}), encoding="utf-8")
    summary = report.build_summary(write_runs(tmp_path, [line("img_a", "v1", 0, 0.5)]), standard)

    assert summary["lessons"] == [lesson]


def test_renders_html_without_server_and_empty_state(tmp_path):
    runs = tmp_path / "runs"
    runs.mkdir()
    summary = report.build_summary(runs, tmp_path / "none.json")
    assert summary["versions"] == [] and summary["demo_case"] is None

    html = report.render_html(summary)
    assert "<script" in html and "</html>" in html
    payload = html.split("window.SUMMARY = ", 1)[1].split(";\n", 1)[0]
    assert json.loads(payload)["versions"] == []


def test_skips_malformed_jsonl_line(tmp_path, capsys):
    runs = write_runs(tmp_path, [line("img_a", "v1", 0, 0.5), line("img_b", "v1", 0, 0.7)])
    path = next(runs.glob("*.jsonl"))
    with path.open("a", encoding="utf-8") as f:
        f.write('{"run_id": "cortada", "task_id"\n')
    summary = report.build_summary(runs, tmp_path / "none.json")

    assert summary["skipped_lines"] == [f"{path.name}:3"]
    assert by_version(summary, "v1")["images"] == 2
    assert f"{path.name}:3" in capsys.readouterr().err


def test_missing_human_intervention_is_not_reported_as_none(tmp_path):
    no_key = line("img_b", "v1", 0, 0.7)
    del no_key["human_intervention"]
    summary = report.build_summary(write_runs(tmp_path, [line("img_a", "v1", 0, 0.5), no_key]), tmp_path / "none.json")

    assert summary["interventions"] == []
    assert summary["interventions_missing"] == 1
    html = report.render_html(summary)
    assert "Sin dato de intervención" in html
    # con la llave presente en todas las líneas el conteo es 0
    (tmp_path / "ok").mkdir()
    clean = report.build_summary(write_runs(tmp_path / "ok", [line("img_a", "v1", 0, 0.5)]), tmp_path / "none.json")
    assert clean["interventions_missing"] == 0


def test_threshold_column_uses_macro_f1(tmp_path):
    # success viene contradictorio a propósito: la columna se calcula de macro_f1 >= 0.6
    rows = [
        line("img_a", "v1", 0, 0.9, success=False),
        line("img_b", "v1", 0, 0.5, success=True),
        line("img_c", "v1", 0, 0.6, success=False),
        line("img_d", "v1", 0, 0.8, success=False),
    ]
    summary = report.build_summary(write_runs(tmp_path, rows), tmp_path / "none.json")

    assert by_version(summary, "v1")["success_rate"]["mean"] == pytest.approx(0.75)


def test_escapes_script_tag_in_payload(tmp_path):
    standard = tmp_path / "estandar.json"
    lesson = {"id": "L01", "when": "x", "then": "cerrar </script><b>x</b>", "evidence": [], "round": 1, "kind": "detect"}
    standard.write_text(json.dumps({"lessons": [lesson]}), encoding="utf-8")
    summary = report.build_summary(write_runs(tmp_path, [line("img_a", "v1", 0, 0.5)]), standard)
    html = report.render_html(summary)

    payload = html.split("window.SUMMARY = ", 1)[1].split(";\n", 1)[0]
    assert "<\\/script>" in payload and "</script>" not in payload
    assert json.loads(payload)["lessons"][0]["then"] == lesson["then"]


def test_baseline_is_a_reference_row_not_a_version(tmp_path):
    rows = [line("img_extra", "baseline", 0, 0.9, expected=["Dent"], predicted=["Dent"])]
    for seed in range(2):
        rows += [
            line("img_a", "v1", seed, 0.0, expected=["Dent"], predicted=[]),
            line("img_a", "v2", seed, 1.0, expected=["Dent"], predicted=["Dent"]),
        ]
    rows.append(line("img_a", "baseline", 0, 0.5, expected=["Dent"], predicted=["Dent", "Scratch"]))
    summary = report.build_summary(write_runs(tmp_path, rows), tmp_path / "none.json")

    assert [v["version"] for v in summary["versions"]] == ["v1", "v2"]
    assert summary["test_images"] == 1
    assert summary["demo_case"]["before"]["version"] == "v1"
    # la base se mide en las mismas imágenes que corrieron las versiones
    base = summary["baseline"]
    assert base["images"] == 1
    assert base["macro_f1"]["mean"] == pytest.approx(0.5)
    assert base["recall_by_class"] == {"Dent": pytest.approx(1.0)}


def test_no_baseline_run_leaves_baseline_empty(tmp_path):
    summary = report.build_summary(write_runs(tmp_path, [line("img_a", "v1", 0, 0.5)]), tmp_path / "none.json")
    assert summary["baseline"] is None


def test_pitch_table_has_baseline_versions_and_ablation(tmp_path):
    rows = [line("img_a", "baseline", 0, 0.5, expected=["Dent"], predicted=["Dent", "Scratch"])]
    rows += [
        line("img_a", "v1", 0, 0.0, expected=["Dent"], predicted=[]),
        line("img_a", "v2", 0, 1.0, expected=["Dent"], predicted=["Dent"]),
        line("img_a", "v2", 0, 0.0, ablation="L07", expected=["Dent"], predicted=[]),
    ]
    summary = report.build_summary(write_runs(tmp_path, rows), tmp_path / "none.json")
    table = report.pitch_table(summary).splitlines()

    assert table[0] == "| Sistema | Macro-F1 | Imágenes con F1 ≥ 0.6 | Recall Dent |"
    assert table[2:] == [
        "| Base constante | 0.50 | 0 % | 100 % |",
        "| v1 | 0.00 | 0 % | 0 % |",
        "| v2 | 1.00 | 100 % | 100 % |",
        "| v2 sin L07 | 0.00 | 0 % | 0 % |",
    ]


def test_separates_v2_tags_and_pairs_ablations(tmp_path):
    rows = []
    for tag, score in [("oai-tpl", 0.8), ("oai-llm", 0.4)]:
        for version, ablation, value in [("v1", None, 0.5), ("v2", None, score), ("v2", "L07", score - 0.1)]:
            row = line("img_a", version, 0, value, ablation=ablation)
            row["run_id"] = f"{tag}-{version}" + (f"-abl-{ablation}" if ablation else "") + "-test"
            rows.append(row)
    summary = report.build_summary(write_runs(tmp_path, rows), tmp_path / "none.json")
    assert len(summary["versions"]) == 4
    versions = {(v["tag"], v["version"]): v for v in summary["versions"]}
    assert versions[("oai-tpl", "v2")]["macro_f1"]["mean"] == pytest.approx(0.8)
    assert versions[("oai-llm", "v2")]["macro_f1"]["mean"] == pytest.approx(0.4)
    assert {a["tag"] for a in summary["ablations"]} == {"oai-tpl", "oai-llm"}
    assert all(a["delta"] == pytest.approx(-0.1) for a in summary["ablations"])
def test_uses_eval_batch_macro_f1_and_flip_rate_when_labels_present(tmp_path):
    from eval import score

    rows = []
    preds = {0: ["Dent"], 1: ["Dent", "Scratch"], 2: ["Dent"]}
    for seed, pred in preds.items():
        rows += [line("img_a", "v1", seed, 0.0, expected=["Dent", "Scratch"], predicted=pred),
                 line("img_b", "v1", seed, 0.0, expected=["Cracked"], predicted=[])]
    summary = report.build_summary(write_runs(tmp_path, rows), tmp_path / "none.json")

    v1 = by_version(summary, "v1")
    expected = [score.macro_f1([(set(p), {"Dent", "Scratch"}), (set(), {"Cracked"})])[0] for p in preds.values()]
    assert v1["macro_f1"]["mean"] == pytest.approx(sum(expected) / 3)
    assert v1["macro_f1_kind"] == "lote"
    # img_a: Scratch cambia entre corridas (1 de 8 clases); img_b: nada cambia
    assert v1["flip_rate"] == pytest.approx((1 / 8 + 0) / 2)
    assert v1["recall_by_class"]["Cracked"] == pytest.approx(0.0)


def test_filename_distinguishes_copied_runs_with_same_run_id(tmp_path):
    runs = tmp_path / "runs"
    runs.mkdir()
    for version, value in [("v1", 0.5), ("v2", 0.7)]:
        row = line("shared", version, 0, value)
        row["run_id"] = f"oai-smoke-{version}-test"
        content = json.dumps(row) + "\n"
        for tag in ("oai-smoke", "oai-smoke2"):
            (runs / f"{tag}-{version}-test.jsonl").write_text(content, encoding="utf-8")
    summary = report.build_summary(runs, tmp_path / "none.json")
    assert {(v["tag"], v["version"]) for v in summary["versions"]} == {
        ("oai-smoke", "v1"), ("oai-smoke", "v2"), ("oai-smoke2", "v1"), ("oai-smoke2", "v2")
    }


def test_v2_labels_identify_the_writer(tmp_path):
    rows = []
    for tag in ("oai-tpl", "oai-llm"):
        row = line("shared", "v2", 0, 0.5)
        row["run_id"] = f"{tag}-v2-test"
        rows.append(row)
    summary = report.build_summary(write_runs(tmp_path, rows), tmp_path / "none.json")
    assert {v["label"] for v in summary["versions"]} == {"v2-template · oai-tpl", "v2-LLM · oai-llm"}


@pytest.mark.parametrize("second_tag", ["oai-tpl", "oai-llm"])
def test_hero_omits_delta_for_different_metrics(tmp_path, second_tag):
    import subprocess

    rows = [line("shared", "v1", 0, 0.5),
            line("shared", "v2", 0, 1.0, expected=["Dent"], predicted=["Dent"])]
    for row, tag in zip(rows, ("oai-tpl", second_tag)):
        row["run_id"] = f"{tag}-{row['version']}-test"
    summary = report.build_summary(write_runs(tmp_path, rows), tmp_path / "none.json")
    script = (ROOT / "demo" / "template.html").read_text().split('<script>')[-1].split('</script>')[0]
    js = 'const window = {SUMMARY: ' + json.dumps(summary) + '}; const app = {}; const document = {getElementById: () => app};\n' + script + '\nprocess.stdout.write(app.innerHTML);'
    html = subprocess.run(["node", "-e", js], check=True, capture_output=True, text=True).stdout
    assert 'class="delta num"' not in html


def test_zero_tokens_and_cost_mean_not_measured(tmp_path):
    rows = [line(f"img_{i}", "v1", 0, 0.5, tokens=0, cost_usd=0.0) for i in range(3)]
    v1 = by_version(report.build_summary(write_runs(tmp_path, rows), tmp_path / "none.json"), "v1")
    assert v1["cost_usd_per_image"] is None and v1["cost_usd_total"] is None
    assert v1["tokens_per_image"] is None


def render(summary):
    import subprocess

    script = (ROOT / "demo" / "template.html").read_text().split('<script>')[-1].split('</script>')[0]
    js = 'const window = {SUMMARY: ' + json.dumps(summary) + '}; const app = {}; const document = {getElementById: () => app};\n' + script + '\nprocess.stdout.write(app.innerHTML);'
    return subprocess.run(["node", "-e", js], check=True, capture_output=True, text=True).stdout


def test_several_experiments_have_no_single_headline_number(tmp_path):
    rows = [line("img_a", "baseline", 0, 0.5, expected=["Dent"], predicted=["Dent", "Scratch"])]
    for tag in ("oai-tpl", "oai-llm"):
        for version in ("v1", "v2"):
            row = line("img_a", version, 0, 0.5)
            row["run_id"] = f"{tag}-{version}-test"
            rows.append(row)
    summary = report.build_summary(write_runs(tmp_path, rows), tmp_path / "none.json")
    assert all(b["label"].startswith("Control sin ver la foto") for b in summary["baselines"])
    assert 'class="big num"' not in render(summary)
