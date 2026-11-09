import json

import pytest
from pydantic import ValidationError

from core.fakes import FakeVisionClient
from core.schemas import InspectionResult
from core.taxonomy import DAMAGES, PARTS
from data.prices import dev_rows, dev_view, load_prices
from data.prices import test_rows as hidden_rows
from inspector.pricing import apply_prices
from inspector.run import build_prompt, inspect_image

ROWS = load_prices("data/precios.csv")
VIEW = dev_view(ROWS)


def fake_with(tmp_path, findings):
    fixture = tmp_path / "result.json"
    fixture.write_text(json.dumps({"image_id": "x", "findings": findings, "discount_mxn": 0}), encoding="utf-8")
    return FakeVisionClient(fixture)


def finding(part, damage, price=1234, conf=0.8):
    return {"part": part, "damage": damage, "confidence": conf, "price_mxn": price, "price_source": "propuesto"}


def test_returns_only_taxonomy_parts_and_damages(tmp_path):
    result = inspect_image("dmg_1", fake_with(tmp_path, [finding("Headlight", "Cracked")]), VIEW)
    assert all(f.part in PARTS and f.damage in DAMAGES for f in result.findings)

    with pytest.raises(ValidationError):
        inspect_image("dmg_2", fake_with(tmp_path, [finding("Wiper", "Broken part")]), VIEW)


def test_prices_from_dev_table_when_row_exists(tmp_path):
    row = dev_rows(ROWS)[0]
    result = inspect_image("dmg_1", fake_with(tmp_path, [finding(row["pieza"], row["daño"], price=1)]), VIEW)

    f = result.findings[0]
    assert f.price_mxn == row["costo_mxn"] and f.price_source == "tabla"
    assert result.discount_mxn == row["costo_mxn"]


def test_proposes_price_when_row_missing(tmp_path):
    listed = {(r["pieza"], r["daño"]) for r in ROWS}
    part, damage = next((p, d) for p in PARTS for d in DAMAGES if (p, d) not in listed)
    result = inspect_image("dmg_1", fake_with(tmp_path, [finding(part, damage, price=2750)]), VIEW)

    f = result.findings[0]
    assert f.price_mxn == 2750 and f.price_source == "propuesto"


def test_never_reads_test_price_rows(tmp_path):
    hidden = hidden_rows(ROWS)[0]
    result = inspect_image("dmg_1", fake_with(tmp_path, [finding(hidden["pieza"], hidden["daño"], price=999)]), VIEW)

    f = result.findings[0]
    assert f.price_source == "propuesto" and f.price_mxn == 999
    assert all((r["pieza"], r["daño"]) != (hidden["pieza"], hidden["daño"]) for r in VIEW)


def test_includes_standard_lessons_in_prompt(tmp_path):
    standard = tmp_path / "estandar.json"
    standard.write_text(json.dumps({"lessons": [
        {"id": "L07", "when": "faro con reflejo", "then": "buscar grietas finas antes de descartar Cracked",
         "evidence": ["dmg_0031"], "round": 1, "kind": "detect"}]}), encoding="utf-8")

    without = build_prompt("versions/v1", None)
    with_lessons = build_prompt("versions/v1", standard)

    assert "L07" not in without
    assert "L07" in with_lessons and "buscar grietas finas antes de descartar Cracked" in with_lessons
    assert with_lessons.startswith(without.rstrip())


def test_full_price_table_never_leaks_test_rows(tmp_path):
    hidden = hidden_rows(ROWS)[0]
    result = inspect_image("dmg_1", fake_with(tmp_path, [finding(hidden["pieza"], hidden["daño"], price=999)]), ROWS)

    f = result.findings[0]
    assert f.price_source == "propuesto" and f.price_mxn == 999


def test_empty_api_key_falls_back_for_local_models(monkeypatch):
    from inspector.run import openai_client_args

    monkeypatch.setenv("OPENAI_API_KEY", "")
    monkeypatch.setenv("OPENAI_BASE_URL", "http://localhost:11434/v1")
    args = openai_client_args()
    assert args["api_key"] and args["base_url"] == "http://localhost:11434/v1"
