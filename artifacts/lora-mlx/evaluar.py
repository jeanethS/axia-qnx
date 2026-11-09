"""Qwen3-VL-2B base contra LoRA en las mismas 20 fotos de test de la corrida principal.

Uso: .venv/bin/python evaluar.py <salida.jsonl> base,lora
"""
import json
import sys
import time
from pathlib import Path

from mlx_vlm import generate, load
from mlx_vlm.prompt_utils import apply_chat_template
from PIL import Image

REPO = Path("/Users/gio/projects/deus-ex-machina-eval")
MODEL = "mlx-community/Qwen3-VL-2B-Instruct-4bit"
DAMAGES = ["Broken part", "Corrosion", "Cracked", "Dent", "Flaking", "Missing part", "Paint chip", "Scratch"]
CANON = {d.lower(): d for d in DAMAGES}
PROMPT = ("Lista los daños visibles en este auto. Responde solo JSON con la forma {\"danos\": [...]}, usando solo "
          "estas clases: " + ", ".join(DAMAGES) + ". Si no hay daño, lista vacía.")

split = json.loads((REPO / "data" / "split.json").read_text())
test_ids = sorted(split["test"])[:20]
labels = {}
for l in (REPO / "data" / "labels.jsonl").read_text().splitlines():
    if l.strip():
        r = json.loads(l)
        labels[r["image_id"]] = r
out = Path(sys.argv[1])
out.unlink(missing_ok=True)
tmp = Path("img-test")
tmp.mkdir(exist_ok=True)


def parse(text):
    try:
        items = json.loads(text[text.index("{"): text.rindex("}") + 1])["danos"]
        return True, sorted({CANON[s.strip().lower()] for s in items if isinstance(s, str) and s.strip().lower() in CANON})
    except (ValueError, KeyError, TypeError):
        return False, []


runs = {"base": ("qwen3vl-2b-base", None), "lora": ("qwen3vl-2b-lora", "adapters")}
for version, adapter in [runs[k] for k in sys.argv[2].split(",")]:
    model, processor = load(MODEL, adapter_path=adapter) if adapter else load(MODEL)
    prompt = apply_chat_template(processor, model.config, PROMPT, num_images=1)
    for image_id in test_ids:
        p = tmp / (Path(image_id).stem + ".jpg")
        if not p.exists():
            im = Image.open(REPO / labels[image_id]["image"]).convert("RGB")
            im.thumbnail((384, 384))
            im.save(p, "JPEG", quality=85)
        t0 = time.time()
        res = generate(model, processor, prompt, [str(p)], max_tokens=96, temperature=0.0, verbose=False)
        text = res.text if hasattr(res, "text") else str(res)
        ok, pred = parse(text)
        with open(out, "a") as fh:
            fh.write(json.dumps({"version": version, "task_id": image_id, "seed": 0, "split": "test",
                                 "predicted": pred, "expected": sorted(labels[image_id]["labels"]), "json_ok": ok,
                                 "output": text, "duration_s": round(time.time() - t0, 2)}, ensure_ascii=False) + "\n")
    print(version, "listo", flush=True)
