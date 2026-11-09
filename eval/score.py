"""Evaluador del inspector. Lo escribe y aprueba el equipo; los agentes no lo editan.

Cambiar este archivo, data/split.json o data/labels.jsonl obliga a repetir todas las corridas.
"""
import argparse
import itertools
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from core.schemas import RunLine  # noqa: E402
from core.taxonomy import DAMAGES  # noqa: E402
from eval.config import SUCCESS_F1  # noqa: E402


def predicted_damages(result):
    return {f.damage for f in result.findings}


def image_f1(pred, gold):
    if not pred and not gold:
        return 1.0
    return 2 * len(pred & gold) / (len(pred) + len(gold))


def macro_f1(pairs):
    """pairs: [(pred, gold)]. F1 por clase sumando TP/FP/FN del lote; se excluye la clase ausente en pred y gold."""
    per_class = {}
    for d in DAMAGES:
        tp = sum(d in p and d in g for p, g in pairs)
        fp = sum(d in p and d not in g for p, g in pairs)
        fn = sum(d not in p and d in g for p, g in pairs)
        if tp + fp + fn == 0:
            continue
        precision = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
        per_class[d] = {"f1": f1, "recall": recall, "support": tp + fn}
    value = sum(v["f1"] for v in per_class.values()) / len(per_class) if per_class else 0.0
    return value, per_class


def flip_rate(runs):
    """Fracción de las 8 clases cuya presencia no es igual en todas las corridas de una imagen."""
    return sum(len({d in r for r in runs}) > 1 for d in DAMAGES) / len(DAMAGES)


def discount_spread(values):
    return max(values) - min(values) if values else None


def price_mae(results, test_rows):
    """Error absoluto medio en MXN, solo contra filas de precio test."""
    hidden = {(r["pieza"], r["daño"]): r["costo_mxn"] for r in test_rows}
    errors = [abs(f.price_mxn - hidden[(f.part, f.damage)])
              for res in results for f in res.findings if (f.part, f.damage) in hidden]
    return sum(errors) / len(errors) if errors else None


def constant_baseline(dev_golds, max_size=4):
    """Inspector que no mira la foto: el set fijo de clases con más success en dev."""
    best, best_hits = set(), -1
    for k in range(1, max_size + 1):
        for combo in itertools.combinations(DAMAGES, k):
            hits = sum(image_f1(set(combo), g) >= SUCCESS_F1 for g in dev_golds)
            if hits > best_hits:
                best, best_hits = set(combo), hits
    return best


def run_line(run_id, task_id, split, version, seed, pred, gold, tokens, cost_usd, duration_s,
             ablation=None, price_mae_mxn=None, human_intervention=None, image_path=None):
    damages = predicted_damages(pred)
    f1 = image_f1(damages, gold)
    return RunLine(run_id=run_id, task_id=task_id, split=split, version=version, ablation=ablation, seed=seed,
                   macro_f1=f1, success=f1 >= SUCCESS_F1, price_mae_mxn=price_mae_mxn, tokens=tokens,
                   cost_usd=cost_usd, duration_s=duration_s, human_intervention=human_intervention,
                   expected=sorted(gold), predicted=sorted(damages), discount_mxn=pred.discount_mxn,
                   image_path=image_path)


def append_lines(path, lines):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as fh:
        for line in lines:
            fh.write(line.model_dump_json() + "\n")


def load_labels(path=ROOT / "data" / "labels.jsonl"):
    rows = [json.loads(l) for l in Path(path).read_text(encoding="utf-8").splitlines() if l.strip()]
    return {r["image_id"]: set(r["labels"]) for r in rows}


def load_split(path=ROOT / "data" / "split.json"):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def baseline_run(out_dir=ROOT / "runs"):
    """Corre la línea base constante sobre test, sin API. Elige el set solo con dev."""
    from core.schemas import Finding, InspectionResult

    labels, split = load_labels(), load_split()
    chosen = constant_baseline([labels[i] for i in split["dev"]])
    pred = InspectionResult(image_id="", discount_mxn=0, findings=[
        Finding(part="Hood", damage=d, confidence=1, price_mxn=0, price_source="propuesto") for d in sorted(chosen)])
    run_id = "baseline-constante"
    lines = [run_line(run_id, i, "test", "baseline", 0, pred, labels[i], 0, 0.0, 0.0) for i in split["test"]]
    path = Path(out_dir) / f"{run_id}.jsonl"
    path.unlink(missing_ok=True)
    append_lines(path, lines)
    value, per_class = macro_f1([(set(l.predicted), set(l.expected)) for l in lines])
    success = sum(l.success for l in lines) / len(lines)
    return {"set": sorted(chosen), "test_images": len(lines), "macro_f1": round(value, 3),
            "success": round(success, 3), "recall": {k: round(v["recall"], 2) for k, v in per_class.items()},
            "path": str(path)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Evaluador del inspector")
    parser.add_argument("command", choices=["baseline"])
    args = parser.parse_args()
    print(json.dumps(baseline_run(), ensure_ascii=False, indent=1))
