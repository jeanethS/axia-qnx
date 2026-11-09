"""Lee en voz el dictamen del inspector, con nombres de taller.

Uso: uv run python inspector/run.py --image FOTO | uv run python demo/voz.py [--out demo/dictamen.mp3] [--play]
     uv run python demo/voz.py --json dictamen.json --out demo/dictamen.mp3

     uv run python demo/voz.py --json dictamen.json --corrige "quita la placa, te faltó un rayón en la puerta delantera"
     uv run python demo/voz.py --json dictamen.json --escucha 6     (graba 6 s del micrófono y transcribe)

Recibe el JSON de InspectionResult (stdin o --json). Con ELEVENLABS_API_KEY en el entorno genera el mp3 con
ElevenLabs; sin key usa la voz del sistema (`say`, solo macOS).

Correcciones del mecánico: tres órdenes, una por frase separada con comas. "quita <pieza>", "agrega/falta <daño> en
<pieza>" y "cambia <pieza> a <daño>". Lo que no entiende no lo aplica y lo dice. El dictamen corregido queda en
demo/dictamen-corregido.json y cada corrección se agrega a demo/correcciones.jsonl con human_intervention.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import unicodedata
import urllib.request
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.schemas import Finding, InspectionResult  # noqa: E402
from data.prices import dev_view, load_prices  # noqa: E402
from inspector.pricing import apply_prices  # noqa: E402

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
        line = f"{PIEZAS[f.part].capitalize()}: {DAÑOS[f.damage]}"
        if not f.price_mxn:
            parts.append(line + ", precio pendiente.")
            continue
        line += f", {f.price_mxn:.0f} pesos"
        parts.append(line + (", precio propuesto." if f.price_source == "propuesto" else "."))
    parts.append(f"Descuento total: {result.discount_mxn:.0f} pesos.")
    return " ".join(parts)


def _norm(text):
    plain = unicodedata.normalize("NFD", text.lower())
    return "".join(c for c in plain if unicodedata.category(c) != "Mn")


def _find(vocab, clause):
    """La clave cuyo nombre de taller aparece en la frase; el nombre más largo gana. None si no hay."""
    hits = [key for key, name in vocab.items() if re.search(rf"\b{_norm(name)}\b", clause)]
    return max(hits, key=lambda key: len(vocab[key]), default=None)


def apply_correction(result, phrase, view):
    """Aplica lo que dijo el mecánico. Regresa (dictamen corregido, cambios hechos, frases que no entendió).
    ponytail: gramática fija de tres órdenes; si el taller habla más libre, pasar la frase por un modelo."""
    findings, done, unclear = list(result.findings), [], []
    # La transcripción suele unir dos órdenes con "y" sin coma: se parte también ahí si sigue un verbo de orden.
    for raw in re.split(r"[,.;]|\s+y\s+(?=(?:te\s+)?(?:quita|borra|sobra|no hay|cambia|agrega|añade|falta|faltó)\b)", phrase):
        clause = _norm(raw).strip()
        if not clause:
            continue
        part, damage = _find(PIEZAS, clause), _find(DAÑOS, clause)
        if re.search(r"\b(quita|borra|sobra|no hay)\b", clause) and part:
            findings = [f for f in findings if not (f.part == part and damage in (None, f.damage))]
            done.append(f"quité {PIEZAS[part]}")
        elif re.search(r"\bcambia\b", clause) and part and damage:
            findings = [f.model_copy(update={"damage": damage}) if f.part == part else f for f in findings]
            done.append(f"cambié {PIEZAS[part]} a {DAÑOS[damage]}")
        elif re.search(r"\b(agrega|anade|falta|falto)\b", clause) and part and damage:
            findings.append(Finding(part=part, damage=damage, confidence=1.0, price_mxn=0, price_source="propuesto"))
            done.append(f"agregué {DAÑOS[damage]} en {PIEZAS[part]}")
        else:
            unclear.append(raw.strip())
    return apply_prices(result.model_copy(update={"findings": findings}), view), done, unclear


def record(seconds, path):
    """Graba del micrófono por defecto con ffmpeg (macOS)."""
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "avfoundation", "-i", ":default", "-t", str(seconds),
                    "-ac", "1", "-ar", "16000", str(path)], check=True)


def transcribe(path, key):
    boundary = uuid.uuid4().hex
    fields = f'--{boundary}\r\nContent-Disposition: form-data; name="model_id"\r\n\r\nscribe_v2\r\n' \
             f'--{boundary}\r\nContent-Disposition: form-data; name="language_code"\r\n\r\nes\r\n' \
             f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="{Path(path).name}"\r\n' \
             f'Content-Type: audio/wav\r\n\r\n'
    body = fields.encode("utf-8") + Path(path).read_bytes() + f"\r\n--{boundary}--\r\n".encode("utf-8")
    request = urllib.request.Request(f"{API}/speech-to-text", data=body, headers={
        "xi-api-key": key, "Content-Type": f"multipart/form-data; boundary={boundary}"})
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.loads(response.read())["text"]


def _call(path, key, body=None):
    request = urllib.request.Request(f"{API}{path}", data=None if body is None else json.dumps(body).encode("utf-8"),
                                     headers={"xi-api-key": key, "Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=60) as response:
        return response.read()


def elevenlabs_mp3(text, key, voice_id=None):
    voice_id = voice_id or json.loads(_call("/voices", key))["voices"][0]["voice_id"]
    return _call(f"/text-to-speech/{voice_id}?output_format=mp3_44100_128", key,
                 {"text": text, "model_id": "eleven_multilingual_v2"})


def speak(text, out, play=False):
    """mp3 con ElevenLabs si hay ELEVENLABS_API_KEY; si no, la voz del sistema."""
    key = os.environ.get("ELEVENLABS_API_KEY")
    if not key:
        print("aviso: sin ELEVENLABS_API_KEY, uso la voz del sistema y no escribo mp3", file=sys.stderr)
        subprocess.run(["say", "-v", "Paulina", text], check=False)
        return
    Path(out).write_bytes(elevenlabs_mp3(text, key, os.environ.get("ELEVENLABS_VOICE_ID")))
    print(f"audio: {out}", file=sys.stderr)
    if play:
        subprocess.run(["afplay", out], check=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--json", default=None, help="archivo con el InspectionResult; por defecto, stdin")
    parser.add_argument("--out", default=str(ROOT / "demo" / "dictamen.mp3"))
    parser.add_argument("--play", action="store_true", help="reproduce al terminar (afplay, macOS)")
    parser.add_argument("--corrige", default=None, help="corrección del mecánico, en texto")
    parser.add_argument("--escucha", type=int, default=None, metavar="SEGUNDOS",
                        help="graba la corrección del micrófono y la transcribe (pide ELEVENLABS_API_KEY y ffmpeg)")
    args = parser.parse_args()

    key = os.environ.get("ELEVENLABS_API_KEY")
    raw = Path(args.json).read_text(encoding="utf-8") if args.json else sys.stdin.read()
    result = InspectionResult.model_validate_json(raw)
    phrase = args.corrige
    if args.escucha:
        if not key:
            sys.exit("--escucha necesita ELEVENLABS_API_KEY para transcribir")
        with tempfile.TemporaryDirectory() as tmp:
            print(f"grabando {args.escucha} s...", file=sys.stderr)
            record(args.escucha, Path(tmp) / "correccion.wav")
            phrase = transcribe(Path(tmp) / "correccion.wav", key)
        print(f"escuché: {phrase}", file=sys.stderr)
    if phrase:
        view = dev_view(load_prices(ROOT / "data" / "precios.csv"))
        fixed, done, unclear = apply_correction(result, phrase, view)
        out_dir = Path(args.out).parent
        (out_dir / "dictamen-corregido.json").write_text(fixed.model_dump_json(indent=2) + "\n", encoding="utf-8")
        with open(out_dir / "correcciones.jsonl", "a", encoding="utf-8") as fh:
            fh.write(json.dumps({"image_id": result.image_id, "frase": phrase, "cambios": done, "sin_entender": unclear,
                                 "antes": result.model_dump(), "despues": fixed.model_dump(),
                                 "human_intervention": "corrección del mecánico por voz"}, ensure_ascii=False) + "\n")
        text = ("Listo, " + ", ".join(done) + ". " if done else "No cambié nada. ")
        text += "".join(f"No entendí: {u}. " for u in unclear)
        text += f"Descuento total: {fixed.discount_mxn:.0f} pesos."
    else:
        text = dictamen_text(result)
    print(text)
    speak(text, args.out, args.play)


if __name__ == "__main__":
    main()
