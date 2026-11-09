import json

import pytest

from core.schemas import InspectionResult
from learn.audit import audit, estimate_tokens, find_errors, merge_lessons, template_writer

DEV_VIEW = [{"pieza": "Headlight", "daño": "Cracked", "costo_mxn": 4200, "fuente": "x"}]


def raw(image_id, findings):
    return InspectionResult.model_validate({
        "image_id": image_id, "discount_mxn": 0,
        "findings": [{"part": p, "damage": d, "confidence": 0.7, "price_mxn": price, "price_source": "propuesto"}
                     for p, d, price in findings]})


def test_writes_lesson_for_missed_damage():
    case = {"image_id": "dmg_1", "raw": raw("dmg_1", [("Hood", "Dent", 3000)]), "expected": ["Dent", "Cracked"]}
    errors = find_errors(case, DEV_VIEW)
    assert {"kind": "detect", "type": "missed", "damage": "Cracked", "image_id": "dmg_1"} in errors

    standard = audit([case], {"lessons": []}, dev_ids={"dmg_1"}, view=DEV_VIEW, writer=template_writer, round_=1)
    lesson = standard["lessons"][0]
    assert lesson["kind"] == "detect" and "Cracked" in lesson["then"]
    assert lesson["evidence"] == ["dmg_1"] and lesson["round"] == 1


def test_writes_price_lesson_for_large_error():
    case = {"image_id": "dmg_2", "raw": raw("dmg_2", [("Headlight", "Cracked", 1000)]), "expected": ["Cracked"]}
    errors = find_errors(case, DEV_VIEW)
    assert any(e["kind"] == "price" and e["proposed"] == 1000 and e["table"] == 4200 for e in errors)

    close = {"image_id": "dmg_3", "raw": raw("dmg_3", [("Headlight", "Cracked", 4000)]), "expected": ["Cracked"]}
    assert not [e for e in find_errors(close, DEV_VIEW) if e["kind"] == "price"]

    standard = audit([case], {"lessons": []}, dev_ids={"dmg_2"}, view=DEV_VIEW, writer=template_writer, round_=1)
    assert [l["kind"] for l in standard["lessons"]] == ["price"]


def test_rejects_lesson_citing_test_id():
    leak = {"id": "L01", "when": "x", "then": "y", "evidence": ["dmg_test"], "round": 1, "kind": "detect"}
    ok = {"id": "L02", "when": "a", "then": "b", "evidence": ["dmg_dev"], "round": 1, "kind": "detect"}
    standard, rejected = merge_lessons({"lessons": []}, [leak, ok], dev_ids={"dmg_dev"})

    assert [l["then"] for l in standard["lessons"]] == ["b"]
    assert rejected == [leak]

    case = {"image_id": "dmg_test", "raw": raw("dmg_test", []), "expected": ["Dent"]}
    with pytest.raises(ValueError):
        audit([case], {"lessons": []}, dev_ids={"dmg_dev"}, view=DEV_VIEW, writer=template_writer, round_=1)


def test_keeps_standard_under_token_cap():
    standard = {"lessons": []}
    many = [{"id": f"L{i}", "when": f"caso {i} " * 20, "then": f"regla {i} " * 20, "evidence": ["d"], "round": 1,
             "kind": "detect"} for i in range(100)]
    standard, rejected = merge_lessons(standard, many, dev_ids={"d"}, token_cap=2000)

    assert estimate_tokens(standard) <= 2000
    assert 0 < len(standard["lessons"]) < 100
    assert len(rejected) == 100 - len(standard["lessons"])
    again, _ = merge_lessons(standard, [many[0]], dev_ids={"d"})
    assert len(again["lessons"]) == len(standard["lessons"])
    json.dumps(again)


def _err(typ, damage, image_id):
    return {"kind": "detect", "type": typ, "damage": damage, "image_id": image_id}


def _price(part, damage, image_id):
    return {"kind": "price", "part": part, "damage": damage, "proposed": 1, "table": 1000, "image_id": image_id}


def test_calibrated_writer_keeps_one_direction_per_class():
    from learn.audit import calibrated_writer

    errors = [_err("missed", "Scratch", f"d{i}") for i in range(5)] + [_err("invented", "Scratch", "d9")]
    errors += [_err("invented", "Dent", "d1"), _err("invented", "Dent", "d2"), _err("missed", "Dent", "d3")]
    errors += [_err("missed", "Cracked", "d4"), _err("invented", "Cracked", "d5")]
    lessons = calibrated_writer(errors, {"lessons": []}, 1)
    by_class = {}
    for l in lessons:
        for c in ("Scratch", "Dent", "Cracked"):
            if c in l["when"]:
                by_class.setdefault(c, []).append(l)

    assert len(by_class["Scratch"]) == 1 and "5" in by_class["Scratch"][0]["then"]
    assert by_class["Scratch"][0]["evidence"] == [f"d{i}" for i in range(5)]
    assert len(by_class["Dent"]) == 1 and "solo si" in by_class["Dent"][0]["then"]
    assert "Cracked" not in by_class  # empate: no hay regla


def test_calibrated_writer_adds_coverage_lesson_when_misses_dominate():
    from learn.audit import calibrated_writer

    errors = [_err("missed", "Scratch", f"d{i}") for i in range(6)] + [_err("invented", "Dent", "d7")]
    first = calibrated_writer(errors, {"lessons": []}, 2)[0]
    assert "8 clases" in first["then"] and first["kind"] == "detect" and first["round"] == 2

    balanced = [_err("missed", "Scratch", "d1"), _err("invented", "Dent", "d2")]
    assert all("8 clases" not in l["then"] for l in calibrated_writer(balanced, {"lessons": []}, 1))


def test_calibrated_writer_caps_price_lessons():
    from learn.audit import calibrated_writer

    errors = []
    for n, part in enumerate(["Hood", "Fender", "Roof", "Trunk", "Mirror", "Grille"]):
        errors += [_price(part, "Dent", f"d{n}_{k}") for k in range(n + 1)]
    price = [l for l in calibrated_writer(errors, {"lessons": []}, 1) if l["kind"] == "price"]

    assert len(price) == 3
    assert [len(l["evidence"]) for l in price] == [6, 5, 4]
