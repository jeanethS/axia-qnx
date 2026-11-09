"""Loop completo: v1 en test, rondas de aprendizaje en dev, builder genera v2, v2 en test y ablación.

Uso:
    uv run python loop.py --dev-n 20 --test-n 20 --rounds 1 --seeds 3 [--generations 2]   # 2: v2 aprende y genera v3
Modelo local (sin key): OPENAI_BASE_URL=http://localhost:11434/v1 INSPECTOR_MODEL=qwen3-vl:8b uv run python loop.py ...

Todo paso de este archivo es automático: human_intervention queda en null. El auditor solo recibe casos dev.
"""
import argparse
import json
import os
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from build.generate import ablate_files, generate_from_template, safe_write  # noqa: E402
from data.prices import dev_view, load_prices, test_rows  # noqa: E402
from eval import score  # noqa: E402
from inspector.pricing import apply_prices  # noqa: E402
from inspector.run import build_prompt  # noqa: E402
from learn.audit import (audit, calibrated_writer, llm_writer, load_standard, save_standard,  # noqa: E402
                         template_writer)


@dataclass
class Config:
    root: Path
    labels: dict
    split: dict
    price_rows: list
    dev_n: int
    test_n: int
    rounds: int
    seeds: list
    model: str
    max_tokens: int
    client_factory: Callable
    run_tag: str
    writer: Callable = template_writer
    image_paths: dict = field(default_factory=dict)
    generations: int = 1


def run_version(cfg, version, prompt, ids, split, ablation=None):
    """Corre una versión sobre ids con todas las semillas. Regresa [(raw, priced, gold)] y escribe runs/."""
    client = cfg.client_factory(prompt)
    hidden = test_rows(cfg.price_rows)
    run_id = f"{cfg.run_tag}-{version}" + (f"-abl-{ablation}" if ablation else "") + f"-{split}"
    path = Path(cfg.root) / "runs" / f"{run_id}.jsonl"
    path.unlink(missing_ok=True)
    out = []
    for seed in cfg.seeds:
        for image_id in ids:
            t0 = time.time()
            try:
                raw = client.inspect(image_id)
            except Exception as exc:  # una imagen que falla no tumba la corrida; queda como predicción vacía
                print(f"[{run_id}] {image_id} seed {seed}: {type(exc).__name__}: {exc}", file=sys.stderr)
                raw = score_empty(image_id)
            priced = apply_prices(raw, dev_view(cfg.price_rows))
            gold = cfg.labels[image_id]
            line = score.run_line(run_id=run_id, task_id=image_id, split=split, version=version, seed=seed,
                                  pred=priced, gold=gold, tokens=int(getattr(client, "last_tokens", 0) or 0),
                                  cost_usd=0.0, duration_s=round(time.time() - t0, 3), ablation=ablation,
                                  price_mae_mxn=score.price_mae([priced], hidden),
                                  image_path=cfg.image_paths.get(image_id))
            score.append_lines(path, [line])
            out.append((raw, priced, gold))
    return out


def score_empty(image_id):
    from core.schemas import InspectionResult

    return InspectionResult(image_id=image_id, findings=[], discount_mxn=0)


def summarize(results):
    pairs = [(score.predicted_damages(p), g) for _, p, g in results]
    value, per_class = score.macro_f1(pairs)
    success = sum(score.image_f1(p, g) >= 0.6 for p, g in pairs) / len(pairs) if pairs else 0.0
    return {"macro_f1": round(value, 3), "success": round(success, 3),
            "recall": {k: round(v["recall"], 2) for k, v in per_class.items()}}


def run(cfg):
    root = Path(cfg.root)
    dev_ids = sorted(cfg.split["dev"])[: cfg.dev_n]
    test_ids = sorted(cfg.split["test"])[: cfg.test_n]
    v1_dir, v2_dir = root / "versions" / "v1", root / "versions" / "v2"
    standard_path = root / "versions" / f"estandar-{cfg.run_tag}.json"
    standard_path.unlink(missing_ok=True)
    summary = {"dev_n": len(dev_ids), "test_n": len(test_ids), "seeds": list(cfg.seeds), "model": cfg.model}

    summary["v1"] = summarize(run_version(cfg, "v1", build_prompt(v1_dir, None), test_ids, "test"))

    standard = load_standard(standard_path)
    for round_ in range(1, cfg.rounds + 1):
        results = run_version(cfg, f"v1-r{round_}", build_prompt(v1_dir, standard_path), dev_ids, "dev")
        cases = [{"image_id": raw.image_id, "raw": raw, "expected": sorted(gold)} for raw, _, gold in results]
        standard = audit(cases, standard, dev_ids, dev_view(cfg.price_rows), cfg.writer, round_)
        save_standard(standard_path, standard)
    lessons = standard.get("lessons", [])
    summary["lessons"] = [f"[{l['id']}] {l['when']}: {l['then']}" for l in lessons]

    base_prompt = (v1_dir / "prompt.md").read_text(encoding="utf-8")
    files = generate_from_template(base_prompt, lessons)
    for name, content in files.items():
        safe_write(v2_dir, name, content)
    summary["v2"] = summarize(run_version(cfg, "v2", build_prompt(v2_dir, None), test_ids, "test"))
    summary["lessons_by_generation"] = {"v2": [l["id"] for l in lessons]}

    if lessons:
        target = max(lessons, key=lambda l: len(l["evidence"]))["id"]
        ablated = ablate_files(files, target)
        for name, content in ablated.items():
            safe_write(v2_dir, f"ablations/{target}/{name}", content)
        ablated_prompt = build_prompt(v2_dir / "ablations" / target, None)
        summary["ablation"] = {"lesson": target,
                               **summarize(run_version(cfg, "v2", ablated_prompt, test_ids, "test", ablation=target))}

    # Generaciones siguientes: la versión anterior vuelve a aprender en dev y el builder genera la nueva
    # con todas las lecciones (heredadas + nuevas), desde el mismo prompt base y con el mismo presupuesto.
    prev_dir, round_ = v2_dir, cfg.rounds
    for gen in range(3, cfg.generations + 2):
        prev = f"v{gen - 1}"
        for _ in range(cfg.rounds):
            round_ += 1
            results = run_version(cfg, f"{prev}-r{round_}", build_prompt(prev_dir, None), dev_ids, "dev")
            cases = [{"image_id": raw.image_id, "raw": raw, "expected": sorted(gold)} for raw, _, gold in results]
            standard = audit(cases, standard, dev_ids, dev_view(cfg.price_rows), cfg.writer, round_)
            save_standard(standard_path, standard)
        lessons = standard.get("lessons", [])
        gen_dir = root / "versions" / f"v{gen}"
        for name, content in generate_from_template(base_prompt, lessons).items():
            safe_write(gen_dir, name, content)
        summary[f"v{gen}"] = summarize(run_version(cfg, f"v{gen}", build_prompt(gen_dir, None), test_ids, "test"))
        summary["lessons_by_generation"][f"v{gen}"] = [l["id"] for l in lessons]
        prev_dir = gen_dir
    return summary


def real_client_factory(model, max_tokens, image_paths):
    from inspector.run import StrandsVisionClient

    return lambda prompt: StrandsVisionClient(prompt, lambda image_id: ROOT / image_paths[image_id], model, max_tokens)


def pick_writer(name, model, max_tokens):
    if name == "llm":
        return llm_writer(model, max_tokens)
    return calibrated_writer if name == "calibrated" else template_writer


def main():
    from dotenv import load_dotenv

    from eval.config import MAX_TOKENS, MODEL

    load_dotenv(ROOT / ".env")
    parser = argparse.ArgumentParser(description="Loop v1 -> lecciones dev -> v2 -> ablación")
    parser.add_argument("--dev-n", type=int, default=20)
    parser.add_argument("--test-n", type=int, default=20)
    parser.add_argument("--rounds", type=int, default=1)
    parser.add_argument("--seeds", type=int, default=3)
    parser.add_argument("--model", default=os.environ.get("INSPECTOR_MODEL", MODEL))
    parser.add_argument("--tag", default=time.strftime("%H%M"))
    parser.add_argument("--generations", type=int, default=1,
                        help="1 = v1 -> v2; 2 = además v2 aprende en dev y genera v3")
    parser.add_argument("--writer", choices=["template", "calibrated", "llm"], default="template",
                        help="quién escribe las lecciones del auditor")
    args = parser.parse_args()

    rows = [json.loads(l) for l in (ROOT / "data" / "labels.jsonl").read_text(encoding="utf-8").splitlines() if l]
    image_paths = {r["image_id"]: r["image"] for r in rows}
    cfg = Config(root=ROOT, labels={r["image_id"]: set(r["labels"]) for r in rows}, split=score.load_split(),
                 price_rows=load_prices(ROOT / "data" / "precios.csv"), dev_n=args.dev_n, test_n=args.test_n,
                 rounds=args.rounds, seeds=list(range(args.seeds)), model=args.model, max_tokens=MAX_TOKENS,
                 client_factory=real_client_factory(args.model, MAX_TOKENS, image_paths), run_tag=args.tag,
                 image_paths=image_paths, writer=pick_writer(args.writer, args.model, MAX_TOKENS),
                 generations=args.generations)
    print(json.dumps(run(cfg), ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
