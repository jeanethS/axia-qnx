"""Lee en voz el dictamen del inspector, con nombres de taller.

Uso: uv run python inspector/run.py --image FOTO | uv run python demo/voz.py [--out demo/dictamen.mp3] [--play]
     uv run python demo/voz.py --json dictamen.json --out demo/dictamen.mp3

Recibe el JSON de InspectionResult (stdin o --json). Con ELEVENLABS_API_KEY en el entorno genera el mp3 con
ElevenLabs; sin key usa la voz del sistema (`say`, solo macOS). No detecta ni cambia nada: solo lee el resultado.
"""
import argparse
import json
import os
import subprocess
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.schemas import InspectionResult  # noqa: E402

API = "https://api.elevenlabs.io/v1"

PIEZAS = {
    "Windshield": "parabrisas", "Back-windshield": "medallón", "Front-window": "ventana delantera",
    "Back-window": "ventana trasera", "Front-door": "puerta delantera", "Back-door": "puerta trasera",
    "Front-wheel": "rueda delantera", "Back-wheel": "rueda trasera", "Front-bumper": "fascia delantera",
    "Back-bumper": "fascia trasera", "Headlight": "faro", "Tail-light": "calavera", "Hood": "cofre",
    "Trunk": "cajuela", "License-plate": "placa", "Mirror": "espejo", "Roof": "techo", "Grille": "parrilla",
    "Rocker-panel": "estribo", "Quarter-panel": "costado trasero", "Fender": "salpicadera",
}
DAÑOS = {
    "Dent": "abolladura", "Cracked": "fisura", "Scratch": "rayón", "Flaking": "pintura descarapelada",
    "Broken part": "pieza rota", "Paint chip": "pintura saltada", "Missing part": "pieza faltante",
    "Corrosion": "corrosión",
}


def dictamen_text(result):
    if not result.findings:
        return "No encontré daños en esta foto."
    n = len(result.findings)
    parts = [f"Encontré {n} {'daño' if n == 1 else 'daños'}."]
    for f in result.findings:
        line = f"{PIEZAS[f.part].capitalize()}: {DAÑOS[f.damage]}, {f.price_mxn:.0f} pesos"
        parts.append(line + (", precio propuesto." if f.price_source == "propuesto" else "."))
    parts.append(f"Descuento total: {result.discount_mxn:.0f} pesos.")
    return " ".join(parts)


def _call(path, key, body=None):
    request = urllib.request.Request(f"{API}{path}", data=None if body is None else json.dumps(body).encode("utf-8"),
                                     headers={"xi-api-key": key, "Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=60) as response:
        return response.read()


def elevenlabs_mp3(text, key, voice_id=None):
    voice_id = voice_id or json.loads(_call("/voices", key))["voices"][0]["voice_id"]
    return _call(f"/text-to-speech/{voice_id}?output_format=mp3_44100_128", key,
                 {"text": text, "model_id": "eleven_multilingual_v2"})


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--json", default=None, help="archivo con el InspectionResult; por defecto, stdin")
    parser.add_argument("--out", default=str(ROOT / "demo" / "dictamen.mp3"))
    parser.add_argument("--play", action="store_true", help="reproduce al terminar (afplay, macOS)")
    args = parser.parse_args()

    raw = Path(args.json).read_text(encoding="utf-8") if args.json else sys.stdin.read()
    text = dictamen_text(InspectionResult.model_validate_json(raw))
    print(text)

    key = os.environ.get("ELEVENLABS_API_KEY")
    if not key:
        print("aviso: sin ELEVENLABS_API_KEY, uso la voz del sistema y no escribo mp3", file=sys.stderr)
        subprocess.run(["say", "-v", "Paulina", text], check=False)
        return
    Path(args.out).write_bytes(elevenlabs_mp3(text, key, os.environ.get("ELEVENLABS_VOICE_ID")))
    print(f"audio: {args.out}", file=sys.stderr)
    if args.play:
        subprocess.run(["afplay", args.out], check=False)


if __name__ == "__main__":
    main()
