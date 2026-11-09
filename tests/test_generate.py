import pytest

from build.generate import ablate_files, generate_from_template, safe_write, validate_generated

BASE = "Eres inspector de autos usados. Reporta los daños visibles.\n"
LESSONS = [
    {"id": "L07", "when": "faro con reflejo o fondo oscuro", "then": "buscar grietas finas antes de descartar Cracked",
     "evidence": ["dmg_0031"], "round": 1, "kind": "detect"},
    {"id": "L09", "when": "rayón en defensa trasera", "then": "usar la fila Scratch de Back-bumper, no proponer precio",
     "evidence": ["dmg_0120"], "round": 1, "kind": "price"},
]


def test_generates_v2_prompt_with_lessons():
    files = generate_from_template(BASE, LESSONS)

    assert set(files) == {"prompt.md", "checklist.md", "price_rules.md"}
    assert files["prompt.md"].startswith(BASE.rstrip())
    assert "buscar grietas finas antes de descartar Cracked" in files["prompt.md"]
    assert "usar la fila Scratch de Back-bumper" in files["price_rules.md"]
    assert "L09" not in files["checklist.md"]


def test_generated_rules_cite_lesson_ids():
    files = generate_from_template(BASE, LESSONS)
    validate_generated(files, LESSONS)
    assert "[L07]" in files["prompt.md"] and "[L09]" in files["prompt.md"]

    missing = {**files, "prompt.md": BASE}
    with pytest.raises(ValueError, match="L07"):
        validate_generated({k: v.replace("[L07]", "") for k, v in missing.items()}, LESSONS)


def test_ablation_replaces_lesson_with_neutral_text_same_length():
    files = generate_from_template(BASE, LESSONS)
    ablated = ablate_files(files, "L07")

    for name in files:
        assert len(ablated[name]) == len(files[name])
        assert "L07" not in ablated[name]
        assert "grietas finas" not in ablated[name]
    assert "[L09]" in ablated["prompt.md"]
    with pytest.raises(ValueError):
        ablate_files(files, "L99")


def test_refuses_to_write_outside_versions_v2(tmp_path):
    root = tmp_path / "versions" / "v2"
    safe_write(root, "prompt.md", "ok")
    safe_write(root, "ablations/L07/prompt.md", "ok")
    assert (root / "ablations" / "L07" / "prompt.md").read_text() == "ok"

    for bad in ["../v1/prompt.md", "/tmp/x.md", "ablations/../../v1/x.md", "../../eval/score.py"]:
        with pytest.raises(ValueError):
            safe_write(root, bad, "nope")
    assert not (tmp_path / "versions" / "v1").exists()


def test_ablation_neutralizes_multiline_lesson():
    lessons = [{**LESSONS[0], "then": "buscar grietas\nreportar Cracked siempre"}, LESSONS[1]]
    files = generate_from_template(BASE, lessons)
    assert "reportar Cracked siempre" in files["prompt.md"]
    ablated = ablate_files(files, "L07")
    assert not any("reportar Cracked siempre" in v for v in ablated.values())
    assert "[L09]" in ablated["prompt.md"]

    llm_style = {"prompt.md": "Base\n- [L07] Cuando faro: buscar grietas\n  reportar Cracked siempre\n- [L09] regla de precio\n",
                 "checklist.md": "x", "price_rules.md": "y"}
    out = ablate_files(llm_style, "L07")["prompt.md"]
    assert "reportar Cracked siempre" not in out and "[L09] regla de precio" in out
    assert len(out) == len(llm_style["prompt.md"])


def test_ablation_keeps_other_lessons_without_bullets():
    files = {"prompt.md": "[L07] grietas\n[L09] precio\n", "checklist.md": "[L07] revisar\nsigue L07\n", "price_rules.md": "[L09] tabla\n"}
    validate_generated(files, [{"id": "L07"}, {"id": "L09"}])
    out = ablate_files(files, "L07")

    assert "[L09] precio" in out["prompt.md"] and "grietas" not in out["prompt.md"]
    assert "revisar" not in out["checklist.md"] and "sigue L07" not in out["checklist.md"]
    assert out["price_rules.md"] == files["price_rules.md"]
    assert all(len(out[k]) == len(files[k]) for k in files)


def test_ablation_neutralizes_nested_bullets_of_the_lesson():
    files = {"prompt.md": "- [L07] Revisar faro:\n  - reportar Cracked siempre\n  * y revisar reflejos\n- [L09] precio\n  - usar tabla\n",
             "checklist.md": "x [L07]", "price_rules.md": "y [L09]"}
    validate_generated(files, [{"id": "L07"}, {"id": "L09"}])
    out = ablate_files(files, "L07")["prompt.md"]

    assert "reportar Cracked siempre" not in out and "revisar reflejos" not in out
    assert "- [L09] precio\n  - usar tabla\n" in out
    assert len(out) == len(files["prompt.md"])


def test_ablation_follows_the_lesson_across_blank_lines():
    files = {"prompt.md": "- [L07] Revisar faro:\n\n  - reportar Cracked siempre\n- [L09] precio\n\nTexto final del prompt.\n",
             "checklist.md": "x [L07]", "price_rules.md": "y [L09]"}
    out = ablate_files(files, "L07")["prompt.md"]

    assert "reportar Cracked siempre" not in out
    assert "- [L09] precio\n\nTexto final del prompt.\n" in out
    assert len(out) == len(files["prompt.md"])

    tail = ablate_files({**files, "prompt.md": "- [L07] regla\n\nTexto final del prompt.\n"}, "L07")["prompt.md"]
    assert tail.endswith("\n\nTexto final del prompt.\n")
