"""Dashboard de resultados: lee runs/*.jsonl y versions/estandar.json, escribe demo/summary.json, demo/report.html y demo/pitch.md.

Uso: uv run python demo/report.py [--runs runs] [--standard versions/estandar.json] [--out demo]

Solo agrega lo que ya está en las corridas. Las métricas por imagen las calcula eval/score.py.
Campos opcionales por línea que el dashboard aprovecha si existen: expected, predicted (clases de daño),
discount_mxn, image_path.
"""
import argparse
import json
import re
import sys
from collections import OrderedDict, defaultdict
from datetime import datetime
from pathlib import Path
from statistics import mean

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from eval import score  # noqa: E402
THRESHOLD = 0.6
BASELINE = "baseline"  # version de runs/baseline-constante.jsonl
PLACEHOLDER = "window.SUMMARY = null;\n"


def _version_key(version):
    return [int(p) if p.isdigit() else p for p in re.split(r"(\d+)", str(version))]


def _load_lines(runs_dir):
    lines, skipped = [], []
    for path in sorted(Path(runs_dir).glob("*.jsonl")):
        for n, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            raw = raw.strip()
            if not raw:
                continue
            try:
                row = json.loads(raw)
                if not isinstance(row, dict):
                    raise ValueError("no es un objeto")
            except ValueError:
                skipped.append(f"{path.name}:{n}")
                print(f"aviso: línea omitida por JSON roto: {path.name}:{n}", file=sys.stderr)
                continue
            source_tag = _tag(row, path.stem)
            if source_tag is not None:
                row["_source_tag"] = source_tag
            lines.append(row)
    return lines, skipped


def _load_lessons(standard_path):
    path = Path(standard_path)
    if not path.exists():
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    return data.get("lessons", []) if isinstance(data, dict) else data


def _spread(values):
    return {"mean": mean(values), "min": min(values), "max": max(values)} if values else None


def _has_labels(rows):
    return bool(rows) and all(r.get("expected") is not None and r.get("predicted") is not None for r in rows)


def _by_seed(rows):
    per_seed = defaultdict(list)
    for r in rows:
        per_seed[r.get("seed")].append(r)
    return per_seed


def _pairs(rows):
    return [(set(r["predicted"]), set(r["expected"])) for r in rows]


def _seed_means(rows):
    """Macro-F1 del lote por semilla con eval.score.macro_f1; sin etiquetas en las líneas, el promedio del F1 por imagen."""
    if _has_labels(rows):
        return [score.macro_f1(_pairs(items))[0] for items in _by_seed(rows).values()]
    return [mean(r["macro_f1"] for r in items) for items in _by_seed(rows).values()]


def _recall_by_class(rows):
    if not _has_labels(rows):
        return None
    per_seed = [score.macro_f1(_pairs(items))[1] for items in _by_seed(rows).values()]
    classes = sorted({c for per_class in per_seed for c, v in per_class.items() if v["support"]})
    return {c: mean(p[c]["recall"] for p in per_seed if c in p and p[c]["support"]) for c in classes} or None


def _consistency(rows):
    by_image = defaultdict(list)
    for r in rows:
        by_image[r["task_id"]].append(r)
    flips, spreads = [], []
    for items in by_image.values():
        if len(items) < 2:
            continue
        if all(r.get("predicted") is not None for r in items):
            flips.append(score.flip_rate([set(r["predicted"]) for r in items]))
        discounts = [r["discount_mxn"] for r in items if r.get("discount_mxn") is not None]
        if len(discounts) > 1:
            spreads.append(max(discounts) - min(discounts))
    return (mean(flips) if flips else None), (mean(spreads) if spreads else None)


def _version_stats(version, rows):
    flip_rate, discount_spread = _consistency(rows)
    prices = [r["price_mae_mxn"] for r in rows if r.get("price_mae_mxn") is not None]
    costs = [r["cost_usd"] for r in rows if r.get("cost_usd") is not None]
    tokens = [r["tokens"] for r in rows if r.get("tokens") is not None]
    # loop.py escribe 0 cuando no instrumenta costo ni tokens: todo en cero es "no medido", no gratis.
    costs = costs if any(costs) else []
    tokens = tokens if any(tokens) else []
    success = defaultdict(list)
    for r in rows:
        success[r.get("seed")].append(1.0 if r["macro_f1"] >= THRESHOLD else 0.0)
    return {
        "version": version,
        "images": len({r["task_id"] for r in rows}),
        "seeds": len({r.get("seed") for r in rows}),
        "macro_f1": _spread(_seed_means(rows)),
        "macro_f1_kind": "lote" if _has_labels(rows) else "promedio por imagen",
        "success_rate": _spread([mean(v) for v in success.values()]),
        "recall_by_class": _recall_by_class(rows),
        "flip_rate": flip_rate,
        "discount_spread_mxn": discount_spread,
        "price_mae_mxn": mean(prices) if prices else None,
        "cost_usd_per_image": mean(costs) if costs else None,
        "cost_usd_total": sum(costs) if costs else None,
        "tokens_per_image": mean(tokens) if tokens else None,
    }


def _case_side(version, rows):
    first = min(rows, key=lambda r: (r.get("seed") is None, r.get("seed")))
    side = {
        "version": version,
        "macro_f1": mean(r["macro_f1"] for r in rows),
        "successes": sum(1 for r in rows if r["macro_f1"] >= THRESHOLD),
        "runs": len(rows),
        "expected": None, "predicted": None, "missed": None, "invented": None,
        "discount_mxn": first.get("discount_mxn"),
        "image_path": first.get("image_path"),
    }
    if "expected" in first and "predicted" in first:
        expected, predicted = first["expected"], first["predicted"]
        side.update(expected=expected, predicted=predicted,
                    missed=[c for c in expected if c not in predicted],
                    invented=[c for c in predicted if c not in expected])
    return side


def _demo_case(full_test, versions):
    if len(versions) < 2:
        return None
    first, last = versions[0], versions[-1]
    by_image = defaultdict(lambda: defaultdict(list))
    for r in full_test:
        by_image[r["task_id"]][r["version"]].append(r)
    best = None
    for task_id, per_version in by_image.items():
        if first not in per_version or last not in per_version:
            continue
        before, after = _case_side(first, per_version[first]), _case_side(last, per_version[last])
        gain = after["macro_f1"] - before["macro_f1"]
        if gain > 0 and (best is None or gain > best["gain"] or (gain == best["gain"] and task_id < best["task_id"])):
            best = {"task_id": task_id, "gain": gain, "before": before, "after": after}
    return best


def _tag(row, run=None):
    if run is None and "_source_tag" in row:
        return row["_source_tag"]
    run = row.get("run_id", "") if run is None else run
    match = re.match(r"^(.*)-" + re.escape(str(row.get("version", ""))) + r"(?:-abl-.*)?-(?:dev|test)$", run)
    return match.group(1) if match else None


def _label(version, tag):
    name = {"oai-tpl": "v2-template", "oai-llm": "v2-LLM", "oai-cal": "v2-calibrado"}.get(tag, version) if version == "v2" else version
    return f"{name} · {tag}" if tag else name


def build_summary(runs_dir, standard_path):
    lines, skipped_lines = _load_lines(runs_dir)
    test = [r for r in lines if r.get("split") == "test"]
    full_test = [r for r in test if not r.get("ablation") and r.get("version") != BASELINE]
    # La base se mide en las mismas imágenes que corrieron las versiones.
    ran = {r["task_id"] for r in full_test}
    base_rows = [r for r in test if r.get("version") == BASELINE and (not ran or r["task_id"] in ran)]

    per_version = defaultdict(list)
    for r in full_test:
        per_version[(_tag(r), r["version"])].append(r)
    tagged = any(tag is not None for tag, _ in per_version)
    stats, ablations, baselines = [], [], []
    for tag in sorted({key[0] for key in per_version}, key=lambda x: x or ""):
        groups = {v: rows for (t, v), rows in per_version.items() if t == tag}
        versions = sorted(groups, key=_version_key)
        # Comparaciones solo con pares imagen/seed presentes en todas las versiones.
        pairs = set.intersection(*({(r["task_id"], r.get("seed")) for r in rows} for rows in groups.values())) if len(groups) > 1 else {(r["task_id"], r.get("seed")) for r in next(iter(groups.values()))}
        baseline_ids = {r["task_id"] for r in test if r.get("version") == BASELINE}
        if baseline_ids:
            pairs = {(task, seed) for task, seed in pairs if task in baseline_ids}
        paired = {v: [r for r in rows if (r["task_id"], r.get("seed")) in pairs] for v, rows in groups.items()}
        for version in versions:
            rows = paired[version] or groups[version]
            if rows:
                item = _version_stats(version, rows)
                item.update(tag=tag, comparable=bool(paired[version]), label=_label(version, tag) + (" (sin pares)" if not paired[version] else ""))
                stats.append(item)
        ids = {task for task, seed in pairs}
        cohort_base = [r for r in test if r.get("version") == BASELINE and r["task_id"] in ids]
        if cohort_base and tagged:
            item = _version_stats(BASELINE, cohort_base)
            item.update(tag=tag, label=f"Control sin ver la foto · {tag}" if tag else "Control sin ver la foto")
            baselines.append(item)
        grouped_ablations = defaultdict(list)
        for r in test:
            if r.get("ablation") and _tag(r) == tag:
                grouped_ablations[(r["version"], r["ablation"])].append(r)
        for (version, lesson), rows in sorted(grouped_ablations.items()):
            common = {(r["task_id"], r.get("seed")) for r in rows} & {(r["task_id"], r.get("seed")) for r in paired.get(version, [])}
            if common:
                rows = [r for r in rows if (r["task_id"], r.get("seed")) in common]
            full_rows = [r for r in paired.get(version, []) if (r["task_id"], r.get("seed")) in common]
            value = mean(_seed_means(rows))
            full = mean(_seed_means(full_rows)) if full_rows and _has_labels(full_rows) == _has_labels(rows) else None
            label = f"{_label(version, tag)} sin {lesson}" + (" (sin pares)" if not common else " (métricas distintas)" if full is None else "")
            ablations.append({"tag": tag, "version": version, "label": label, "lesson": lesson, "full": full, "ablated": value,
                              "delta": value - full if full is not None else None, "seeds": len({r.get("seed") for r in rows}),
                              "stats": dict(_version_stats(label, rows), label=label)})
    versions = sorted({r["version"] for r in full_test}, key=_version_key)

    interventions = OrderedDict()
    for r in lines:
        what = r.get("human_intervention")
        if what:
            key = (r["version"], r["run_id"], what)
            interventions[key] = interventions.get(key, 0) + 1

    return {
        "generated_at": datetime.now().astimezone().isoformat(timespec="minutes"),
        "test_images": len({r["task_id"] for r in full_test}),
        "dev_lines": sum(1 for r in lines if r.get("split") == "dev"),
        "versions": stats,
        "baseline": _version_stats(BASELINE, base_rows) if base_rows and not tagged else None,
        "baselines": baselines,
        "baseline_labels": sorted({c for r in base_rows for c in r.get("predicted", [])}),
        "ablations": ablations,
        "demo_case": _demo_case(full_test, versions) if not tagged else None,
        "lessons": _load_lessons(standard_path),
        "skipped_lines": skipped_lines,
        "interventions_missing": sum(1 for r in lines if "human_intervention" not in r),
        "interventions": [{"version": v, "run_id": run, "what": what, "lines": n} for (v, run, what), n in interventions.items()],
    }


def pitch_table(summary):
    """Tabla en Markdown para el pitch: base constante, versiones y ablaciones, con recall por clase."""
    rows = [dict(summary["baseline"], version="Base constante")] if summary.get("baseline") else []
    rows += summary.get("baselines", []) + summary["versions"] + [a["stats"] for a in summary["ablations"]]
    classes = sorted({c for r in rows for c in (r["recall_by_class"] or {})})

    def pct(value):
        return "—" if value is None else f"{round(value * 100)} %"

    head = ["Sistema", "Macro-F1", f"Imágenes con F1 ≥ {THRESHOLD}"] + [f"Recall {c}" for c in classes]
    out = ["| " + " | ".join(head) + " |", "|" + " --- |" * len(head)]
    for r in rows:
        cells = [r.get("label", r["version"]), f"{r['macro_f1']['mean']:.2f}", pct(r["success_rate"]["mean"])]
        cells += [pct((r["recall_by_class"] or {}).get(c)) for c in classes]
        out.append("| " + " | ".join(cells) + " |")
    return "\n".join(out) + "\n"


def render_html(summary, template_path=HERE / "template.html"):
    template = Path(template_path).read_text(encoding="utf-8")
    payload = json.dumps(summary, ensure_ascii=False).replace("</", "<\\/")
    return template.replace(PLACEHOLDER, f"window.SUMMARY = {payload};\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--runs", default="runs")
    parser.add_argument("--standard", default="versions/estandar.json")
    parser.add_argument("--out", default=str(HERE))
    args = parser.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    summary = build_summary(args.runs, args.standard)
    (out / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out / "report.html").write_text(render_html(summary), encoding="utf-8")
    (out / "pitch.md").write_text(pitch_table(summary), encoding="utf-8")
    print(f"{out / 'report.html'} · {len(summary['versions'])} versiones · {summary['test_images']} imágenes test")


if __name__ == "__main__":
    main()
