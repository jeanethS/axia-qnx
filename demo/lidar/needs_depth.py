"""Marca qué hallazgos piden una toma de profundidad (LiDAR) antes de cerrar el dictamen.

Regla: una abolladura (Dent) que el inspector reporta con confianza menor al umbral es dudosa en una foto plana;
la profundidad del escaneo decide si existe y qué tan grande es. Es código, no llama al modelo.

Uso: uv run python demo/lidar/needs_depth.py resultado.json [--threshold 0.6]
"""
import argparse
import json
import sys

DEPTH_DAMAGES = {"Dent"}
DEFAULT_THRESHOLD = 0.6


def depth_requests(result, threshold=DEFAULT_THRESHOLD):
    requests = []
    for finding in result.get("findings", []):
        confidence = finding.get("confidence")
        if finding.get("damage") in DEPTH_DAMAGES and confidence is not None and confidence < threshold:
            requests.append({
                "image_id": result.get("image_id"),
                "part": finding.get("part"),
                "damage": finding.get("damage"),
                "confidence": confidence,
                "request": "lidar",
                "reason": f"{finding.get('damage')} en {finding.get('part')} con confianza {confidence:.2f} < {threshold:.2f}: "
                          "pedir toma de profundidad",
            })
    return requests


def main():
    parser = argparse.ArgumentParser(description="Hallazgos que piden toma LiDAR")
    parser.add_argument("result", help="InspectionResult en JSON (salida de inspector/run.py)")
    parser.add_argument("--threshold", type=float, default=DEFAULT_THRESHOLD)
    args = parser.parse_args()
    with open(args.result, encoding="utf-8") as fh:
        requests = depth_requests(json.load(fh), args.threshold)
    json.dump(requests, sys.stdout, ensure_ascii=False, indent=2)
    print()


if __name__ == "__main__":
    main()
