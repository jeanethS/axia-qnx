import pytest
from pathlib import Path
from pydantic import ValidationError

from core.fakes import FakeVisionClient
from core.schemas import Finding, Lesson, RunLine


def test_rejects_damage_outside_taxonomy():
    with pytest.raises(ValidationError):
        Finding(part="Headlight", damage="Alien", confidence=0.8, price_mxn=1, price_source="tabla")


def test_rejects_part_outside_taxonomy():
    with pytest.raises(ValidationError):
        Finding(part="Alien", damage="Dent", confidence=0.8, price_mxn=1, price_source="tabla")


def test_run_line_has_required_fields():
    with pytest.raises(ValidationError):
        RunLine(run_id="run", split="test", version="v1")


def test_run_line_records_human_intervention():
    line = RunLine(run_id="run", task_id="dmg_1", split="test", version="v1", ablation=None,
                   seed=1, macro_f1=1, success=True, price_mae_mxn=None, tokens=1,
                   cost_usd=0, duration_s=1, human_intervention="Equipo corrigió etiqueta")
    assert line.human_intervention == "Equipo corrigió etiqueta"


def test_lesson_requires_evidence_ids():
    with pytest.raises(ValidationError):
        Lesson.model_validate({"id": "L01", "when": "w", "then": "t", "evidence": [], "round": 1, "kind": "detect"})


def test_fake_vision_reads_fixture():
    result = FakeVisionClient(Path(__file__).parent / "fixtures/inspection.json").inspect("other_image")
    assert result.image_id == "other_image"
    assert result.findings[0].damage == "Broken part"
