"""Evalúa si el ritmo de cuatro segundos se repite en los cuatro siguientes."""
import argparse
import csv
import hashlib
import json
import math
import struct
import subprocess
import time
import wave
from pathlib import Path

from learn.audio_rsi import BASE, keep, train

ENGINE = Path(__file__).resolve().parent / "qnx/dist/axia"
FRAMES = 4 * 16000


def evidence(peaks, hz):
    """Soporte del periodo y equilibrio de amplitud, solo en la ventana inicial."""
    if hz <= 0:
        return 0, 0
    lag = round(200 / hz)
    halves = peaks[:400], peaks[400:]
    correlations, energies = [], []
    for half in halves:
        mean = sum(half) / len(half)
        centered = [v - mean for v in half]
        left, right = centered[:-lag], centered[lag:]
        norm = math.sqrt(sum(x*x for x in left) * sum(x*x for x in right))
        dot = sum(x*y for x, y in zip(left, right))
        correlations.append(max(0, dot / norm) if norm else 0)
        energies.append(sum(x*x for x in centered))
    balance = math.sqrt(min(energies) / max(energies)) if max(energies) else 0
    return round(100 * min(correlations)), round(100 * balance)


def measure(pcm):
    # Igual que el navegador: máximo absoluto de cada intervalo de 5 ms.
    peaks = bytes((max(map(abs, block)) * 255 + 16384) // 32768
                  for block in struct.iter_unpack("<80h", pcm))
    trace = struct.pack("<4sHBB", b"AX01", 0, 0, 40) + peaks.ljust(1200, b"\0") + b"\xff" * 1200
    result = json.loads(subprocess.check_output([ENGINE], input=trace))
    result["support"], result["balance"] = evidence(peaks, result.get("hz", 0))
    return result


def pair(path):
    with wave.open(str(path), "rb") as wav:
        if (wav.getframerate(), wav.getnchannels(), wav.getsampwidth()) != (16000, 1, 2):
            raise ValueError("Se requiere WAV PCM mono de 16 bits a 16 kHz")
        windows = (wav.readframes(FRAMES), wav.readframes(FRAMES))
    if any(len(w) != 2 * FRAMES for w in windows):
        raise ValueError("Se requieren al menos ocho segundos sin repetir")
    return windows


def repeats(first, second):
    ref, new = (round(f["hz"] * 1000) for f in (first, second))
    return (first["finding"] in ("modulation", "periodic")
            and first["finding"] == second["finding"]
            and ref > 0 and abs(new - ref) * 10 <= ref)


def load(manifest):
    sets = {"dev": [], "val": [], "test": []}
    groups, windows = set(), set()
    with manifest.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            if row["split"] not in sets:
                raise ValueError("Partición desconocida")
            group = row["group"].strip()
            if not group or group in groups:
                raise ValueError("Grupo vacío o repetido")
            groups.add(group)
            a, b = pair(manifest.parent / row["path"])
            for pcm in (a, b):
                digest = hashlib.sha256(pcm).digest()
                if digest in windows:
                    raise ValueError("Ventana repetida")
                windows.add(digest)
            first, second = measure(a), measure(b)
            sets[row["split"]].append((first, repeats(first, second)))
    if len(sets["dev"]) < 6 or not sets["val"] or not sets["test"]:
        raise ValueError("Faltan casos independientes para desarrollo, validación o prueba")
    return sets


def evaluate(policy, cases):
    decisions = [(keep(policy, x), y) for x, y in cases]
    tp = sum(k and y for k, y in decisions)
    fp = sum(k and not y for k, y in decisions)
    positives = sum(y for _, y in decisions)
    negatives = len(cases) - positives
    balanced = (tp / positives + 1 - fp / negatives) / 2 if positives and negatives else None
    return dict(n=len(cases), confirmed=positives, kept=tp + fp, false_keep=fp,
                missed=positives - tp, balanced_accuracy=balanced)


def improves(metrics, reference):
    errors = ("false_keep", "missed")
    return (metrics["balanced_accuracy"] is not None
            and all(metrics[k] <= reference[k] for k in errors)
            and any(metrics[k] < reference[k] for k in errors))


def experiment(sets, rounds=12, *, ablate=False):
    # El aprendiz solo recibe desarrollo. Se cierran las políticas antes de puntuar.
    runs = []
    versions = ["base", "fixed", "adaptive"]
    if ablate:
        versions.extend(["family", "keys"])
    for seed in (0, 1, 2):
        for version in versions:
            start = time.perf_counter()
            policy, history = (BASE, []) if version == "base" else train(
                sets["dev"], adaptive=version in ("adaptive", "family"),
                rank_keys=version in ("adaptive", "keys"), seed=seed, rounds=rounds)
            runs.append(dict(task_id="audio-repeat", version=version, seed=seed,
                             policy=policy, history=history, cost_usd=0, human_intervention=None,
                             duration_s=time.perf_counter() - start))
    for split in ("val", "test"):
        references = {}
        for run in runs:
            metrics = evaluate(run["policy"], sets[split])
            prior = references.setdefault(run["seed"], [])
            success = all(improves(metrics, ref) for ref in prior) if prior else None
            if run["version"] in ("base", "fixed"):
                prior.append(metrics)
            yield dict(run, split=split, metrics=metrics, success=success)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--out", type=Path, default=Path("runs/audio/experiment.jsonl"))
    parser.add_argument("--ablate", action="store_true", help="Aísla el efecto de cada selector")
    args = parser.parse_args()
    rows = list(experiment(load(args.manifest), ablate=args.ablate))
    args.out.parent.mkdir(exist_ok=True, parents=True)
    with args.out.open("x", encoding="utf-8") as out:
        for row in rows:
            print(json.dumps(row, allow_nan=False), file=out)
            m = row["metrics"]
            print(row["split"], row["version"], row["seed"], f'conserva={m["kept"]}/{m["n"]}',
                  f'aceptaciones falsas={m["false_keep"]}', f'omisiones={m["missed"]}')
    if all(r["success"] for r in rows if r["version"] == "adaptive"):
        print("Ventaja observada en ambas particiones. Requiere revisión independiente.")
    else:
        print("Sin ventaja consistente de la práctica adaptativa. Se conserva la referencia.")


if __name__ == "__main__":
    main()
