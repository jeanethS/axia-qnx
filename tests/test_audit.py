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
