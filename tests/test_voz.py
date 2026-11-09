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


VIEW = [{"pieza": "Hood", "daño": "Scratch", "costo_mxn": 1800}, {"pieza": "Front-door", "daño": "Scratch", "costo_mxn": 2000}]


def base():
    return result([finding("Hood", "Dent", 3500), finding("License-plate", "Missing part", 500, "propuesto")], 4000)


def pairs(r):
    return [(f.part, f.damage) for f in r.findings]


def test_correction_removes_an_invented_finding():
    fixed, done, unclear = voz.apply_correction(base(), "Quita la placa.", VIEW)
    assert pairs(fixed) == [("Hood", "Dent")] and fixed.discount_mxn == 3500
    assert done == ["quité placa"] and unclear == []


def test_correction_adds_a_missed_finding_with_table_price():
    fixed, done, _ = voz.apply_correction(base(), "te faltó un rayón en la puerta delantera", VIEW)
    added = fixed.findings[-1]
    assert (added.part, added.damage, added.price_mxn, added.price_source) == ("Front-door", "Scratch", 2000, "tabla")
    assert added.confidence == 1.0 and fixed.discount_mxn == 6000
    assert done == ["agregué rayón en puerta delantera"]


def test_correction_changes_the_damage_and_reprices():
    fixed, done, _ = voz.apply_correction(base(), "cambia el cofre a rayón", VIEW)
    assert pairs(fixed)[0] == ("Hood", "Scratch") and fixed.findings[0].price_mxn == 1800
    assert done == ["cambié cofre a rayón"]


def test_correction_handles_several_clauses_and_reports_what_it_missed():
    fixed, done, unclear = voz.apply_correction(base(), "quita la placa, agrega rayón en la puerta, y ponle flores", VIEW)
    assert pairs(fixed) == [("Hood", "Dent")]
    assert done == ["quité placa"] and unclear == ["agrega rayón en la puerta", "y ponle flores"]


def test_added_finding_without_table_price_is_read_as_pending():
    fixed, _, _ = voz.apply_correction(base(), "agrega corrosión en el techo", VIEW)
    assert "Techo: corrosión, precio pendiente." in voz.dictamen_text(fixed)


def test_correction_splits_orders_joined_by_y_as_transcription_writes_them():
    fixed, done, unclear = voz.apply_correction(base(), "Quita la placa y te faltó un rayón en la puerta delantera", VIEW)
    assert pairs(fixed) == [("Hood", "Dent"), ("Front-door", "Scratch")]
    assert done == ["quité placa", "agregué rayón en puerta delantera"] and unclear == []
