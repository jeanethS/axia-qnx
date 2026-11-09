import json

import pytest

from core.schemas import Finding, InspectionResult, RunLine
from eval import score


def result(*pairs, image_id="img"):
    findings = [Finding(part=p, damage=d, confidence=0.9, price_mxn=price, price_source="tabla")
                for p, d, price in pairs]
    return InspectionResult(image_id=image_id, findings=findings, discount_mxn=sum(f.price_mxn for f in findings))


def test_macro_f1_is_one_for_exact_match():
    pred = score.predicted_damages(result(("Hood", "Dent", 1), ("Fender", "Scratch", 1)))
    assert score.image_f1(pred, {"Dent", "Scratch"}) == 1.0


def test_macro_f1_penalizes_missed_damage():
    assert score.image_f1({"Dent"}, {"Dent", "Scratch"}) == pytest.approx(2 / 3)
    assert score.image_f1({"Dent"}, {"Dent", "Scratch", "Corrosion"}) == pytest.approx(0.5)


def test_invented_damage_lowers_f1():
    assert score.image_f1({"Dent", "Corrosion"}, {"Dent"}) == pytest.approx(2 / 3)


def test_empty_prediction_and_empty_gold_is_perfect():
    assert score.image_f1(set(), set()) == 1.0
    assert score.image_f1({"Dent"}, set()) == 0.0


def test_same_damage_on_two_parts_counts_once():
    pred = score.predicted_damages(result(("Hood", "Dent", 1), ("Fender", "Dent", 1)))
    assert pred == {"Dent"}


def test_per_class_recall_counts_missed_damage():
    _, per_class = score.macro_f1([({"Dent"}, {"Dent"}), (set(), {"Dent"})])
    assert per_class["Dent"]["recall"] == 0.5


def test_batch_macro_f1_excludes_classes_absent_everywhere():
    value, per_class = score.macro_f1([({"Dent"}, {"Dent"})])
    assert value == 1.0 and set(per_class) == {"Dent"}


def test_class_predicted_but_never_in_gold_scores_zero():
    value, per_class = score.macro_f1([({"Dent", "Corrosion"}, {"Dent"})])
    assert per_class["Corrosion"]["f1"] == 0.0 and value == 0.5


def test_flip_rate_is_zero_for_identical_runs():
    assert score.flip_rate([{"Dent"}, {"Dent"}, {"Dent"}]) == 0.0
    assert score.flip_rate([{"Dent", "Scratch"}, {"Dent"}, {"Dent"}]) == pytest.approx(1 / 8)


def test_discount_spread_is_max_minus_min():
    assert score.discount_spread([1000, 1500, 1200]) == 500
    assert score.discount_spread([]) is None


def test_price_mae_ignores_dev_rows():
    rows = [{"pieza": "Headlight", "daño": "Broken part", "costo_mxn": 3500},
            {"pieza": "Hood", "daño": "Dent", "costo_mxn": 2000}]
    test_rows = rows[:1]
    pred = result(("Headlight", "Broken part", 4000), ("Hood", "Dent", 9999))
    assert score.price_mae([pred], test_rows) == 500
    assert score.price_mae([result(("Hood", "Dent", 1))], test_rows) is None


def test_constant_baseline_picks_best_set_on_dev():
    golds = [{"Dent", "Scratch"}, {"Dent", "Scratch"}, {"Dent", "Scratch", "Flaking"}, {"Corrosion"}]
    chosen = score.constant_baseline(golds)
    assert chosen == {"Dent", "Scratch"}


def test_writes_run_line_with_required_fields(tmp_path):
    line = score.run_line(run_id="r1", task_id="img", split="test", version="v1", seed=0,
                          pred=result(("Hood", "Dent", 1500)), gold={"Dent", "Scratch"},
                          tokens=100, cost_usd=0.001, duration_s=1.5)
    path = tmp_path / "runs" / "r1.jsonl"
    score.append_lines(path, [line])
    data = json.loads(path.read_text().splitlines()[0])
    RunLine.model_validate(data)
    assert data["human_intervention"] is None
    assert data["macro_f1"] == pytest.approx(2 / 3) and data["success"] is True
    assert data["expected"] == ["Dent", "Scratch"] and data["predicted"] == ["Dent"]
    assert data["discount_mxn"] == 1500
