"""Ablación por tipo: corre una versión ya generada con todas sus lecciones de un tipo (price o detect) neutralizadas.

Uso: uv run python ablate_kind.py --tag g54mini-40 --version v2 --kind price --test-n 40 --seeds 3 --model gpt-5.4-mini
Lee versions/<version>/ y versions/estandar-<tag>.json; escribe runs/<tag>-<version>-abl-<kind>-test.jsonl.
Mismo lote test, mismas semillas y mismo presupuesto que la corrida original; el texto neutro conserva el largo.
"""
import argparse
import json
import os
import time

import loop
from build.generate import FILES, ablate_files, safe_write
from data.prices import load_prices
from eval import score
from inspector.run import build_prompt


def main():
    from dotenv import load_dotenv

    from eval.config import MAX_TOKENS, MODEL

    load_dotenv(loop.ROOT / ".env")
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--tag", required=True)
    p.add_argument("--version", default="v2")
    p.add_argument("--kind", choices=["price", "detect"], default="price")
    p.add_argument("--test-n", type=int, default=20)
    p.add_argument("--seeds", type=int, default=3)
    p.add_argument("--model", default=os.environ.get("INSPECTOR_MODEL", MODEL))
    a = p.parse_args()

    vdir = loop.ROOT / "versions" / a.version
    files = {n: (vdir / n).read_text(encoding="utf-8") for n in FILES}
    lessons = json.loads((loop.ROOT / "versions" / f"estandar-{a.tag}.json").read_text(encoding="utf-8"))["lessons"]
    ids = [l["id"] for l in lessons if l["kind"] == a.kind and f"[{l['id']}]" in files["prompt.md"]]
    for lesson_id in ids:
        files = ablate_files(files, lesson_id)
    for name, content in files.items():
        safe_write(vdir, f"ablations/{a.kind}/{name}", content)

    rows = [json.loads(l) for l in (loop.ROOT / "data" / "labels.jsonl").read_text(encoding="utf-8").splitlines() if l]
    image_paths = {r["image_id"]: r["image"] for r in rows}
    cfg = loop.Config(root=loop.ROOT, labels={r["image_id"]: set(r["labels"]) for r in rows}, split=score.load_split(),
                      price_rows=load_prices(loop.ROOT / "data" / "precios.csv"), dev_n=0, test_n=a.test_n, rounds=0,
                      seeds=list(range(a.seeds)), model=a.model, max_tokens=MAX_TOKENS,
                      client_factory=loop.real_client_factory(a.model, MAX_TOKENS, image_paths), run_tag=a.tag,
                      image_paths=image_paths)
    test_ids = sorted(cfg.split["test"])[: a.test_n]
    prompt = build_prompt(vdir / "ablations" / a.kind, None)
    out = loop.summarize(loop.run_version(cfg, a.version, prompt, test_ids, "test", ablation=a.kind))
    print(json.dumps({"ablated": ids, **out}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
