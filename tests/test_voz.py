import importlib.util
import json
from pathlib import Path

from core.schemas import InspectionResult
from core.taxonomy import DAMAGES, PARTS

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("demo_voz", ROOT / "demo" / "voz.py")
voz = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(voz)


def result(findings, discount):
    return InspectionResult.model_validate({"image_id": "x.jpg", "findings": findings, "discount_mxn": discount})


def finding(part, damage, price, source="tabla"):
    return {"part": part, "damage": damage, "confidence": 0.8, "price_mxn": price, "price_source": source}


def test_every_part_and_damage_has_a_workshop_name():
    assert set(voz.PIEZAS) == set(PARTS) and set(voz.DAÑOS) == set(DAMAGES)


def test_reads_each_finding_and_the_total():
    fixture = json.loads((ROOT / "tests/fixtures/inspection.json").read_text(encoding="utf-8"))
    assert voz.dictamen_text(InspectionResult.model_validate(fixture)) == (
        "Encontré 1 daño. Faro: pieza rota, 3500 pesos. Descuento total: 3500 pesos."
    )


def test_says_when_a_price_is_a_proposal():
    text = voz.dictamen_text(result([finding("Fender", "Dent", 2750, "propuesto"), finding("Hood", "Scratch", 1800)], 4550))
    assert text == ("Encontré 2 daños. Salpicadera: abolladura, 2750 pesos, precio propuesto. "
                    "Cofre: rayón, 1800 pesos. Descuento total: 4550 pesos.")


def test_says_so_when_nothing_was_found():
    assert voz.dictamen_text(result([], 0)) == "No encontré daños en esta foto."
