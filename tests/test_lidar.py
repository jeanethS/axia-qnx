import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("needs_depth", ROOT / "demo" / "lidar" / "needs_depth.py")
needs_depth = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(needs_depth)


def result(*findings):
    return {"image_id": "dmg_0412", "findings": [
        {"part": part, "damage": damage, "confidence": conf, "price_mxn": 2500, "price_source": "tabla"}
        for part, damage, conf in findings], "discount_mxn": 2500 * len(findings)}


def test_flags_low_confidence_dent_for_depth():
    requests = needs_depth.depth_requests(result(("Front-door", "Dent", 0.42)), threshold=0.6)

    assert len(requests) == 1
    req = requests[0]
    assert req["image_id"] == "dmg_0412"
    assert req["part"] == "Front-door" and req["damage"] == "Dent"
    assert req["confidence"] == 0.42
    assert req["request"] == "lidar"
    assert "0.42" in req["reason"] and "0.60" in req["reason"]


def test_ignores_confident_or_non_dent_findings():
    requests = needs_depth.depth_requests(result(
        ("Hood", "Dent", 0.85),            # abolladura clara: no hace falta profundidad
        ("Hood", "Dent", 0.6),             # en el umbral: no se pide
        ("Headlight", "Cracked", 0.3),     # no es abolladura
        ("Front-bumper", "Scratch", 0.2),  # no es abolladura
    ), threshold=0.6)

    assert requests == []
