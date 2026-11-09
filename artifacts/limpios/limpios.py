"""Exploración: falsas alarmas en autos sin daño. v1 y v2 de cada experimento, mismo modelo y config.

Uso, desde la raíz del repo: uv run python artifacts/limpios/limpios.py <dir_imagenes> <salida.jsonl> [seeds]
Gold de cada foto = sin daños. Éxito = el inspector no reporta ningún daño.
"""
import json
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path.cwd()
sys.path.insert(0, str(ROOT))

from dotenv import load_dotenv  # noqa: E402

from build.generate import generate_from_template, safe_write  # noqa: E402
from eval import score  # noqa: E402
from eval.config import MAX_TOKENS, MODEL  # noqa: E402
from inspector.run import StrandsVisionClient, build_prompt  # noqa: E402

load_dotenv(ROOT / ".env")
images = sorted(p for p in Path(sys.argv[1]).iterdir() if p.suffix.lower() in {".jpg", ".jpeg", ".png"})
out = Path(sys.argv[2])
seeds = range(int(sys.argv[3]) if len(sys.argv) > 3 else 1)
v1_dir = ROOT / "versions" / "v1"
base_prompt = (v1_dir / "prompt.md").read_text(encoding="utf-8")

prompts = {"v1": build_prompt(v1_dir, None)}
tmp = Path(tempfile.mkdtemp())
for tag in ("oai-tpl", "oai-llm", "oai-cal"):
    lessons = json.loads((ROOT / "versions" / f"estandar-{tag}.json").read_text())["lessons"]
    d = tmp / tag
    for name, content in generate_from_template(base_prompt, lessons).items():
        safe_write(d, name, content)
    prompts[f"{tag}-v2"] = build_prompt(d, None)

by_name = {p.name: p for p in images}
out.unlink(missing_ok=True)
for version, prompt in prompts.items():
    client = StrandsVisionClient(prompt, lambda image_id: by_name[image_id], MODEL, MAX_TOKENS)
    alarms = 0
    for seed in seeds:
        for img in images:
            t0 = time.time()
            try:
                raw = client.inspect(img.name)
                damages = sorted(score.predicted_damages(raw))
                error = None
            except Exception as exc:  # cuenta como fallo, no como acierto
                damages, error = None, f"{type(exc).__name__}"
            alarms += damages != []
            with open(out, "a", encoding="utf-8") as fh:
                fh.write(json.dumps({"version": version, "task_id": img.name, "seed": seed, "model": MODEL,
                                     "predicted": damages, "expected": [], "error": error,
                                     "duration_s": round(time.time() - t0, 2)}) + "\n")
    total = len(images) * len(seeds)
    print(f"{version}: {alarms}/{total} con falsa alarma o fallo ({alarms / total:.0%})", flush=True)
print("control sin ver la foto: 100% falsa alarma (siempre reporta 4 daños)")
