import hashlib
import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("data_build", ROOT / "data" / "build.py")
build = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(build)


def make_dataset(root, annotations):
    """annotations: {image name: [class titles]} in the Supervisely layout of the HF mirror."""
    (root / "File1" / "ann").mkdir(parents=True)
    (root / "File1" / "img").mkdir(parents=True)
    meta = {"classes": [{"title": t} for t in build.DAMAGES]}
    (root / "meta.json").write_text(json.dumps(meta), encoding="utf-8")
    for name, classes in annotations.items():
        objects = [{"classTitle": c, "points": {"exterior": [[0, 0], [5, 0], [5, 5]], "interior": []}} for c in classes]
        (root / "File1" / "ann" / f"{name}.json").write_text(json.dumps({"objects": objects}), encoding="utf-8")
        (root / "File1" / "img" / name).write_bytes(b"jpg")
    return root


def test_extracts_damage_classes_from_polygons(tmp_path):
    root = make_dataset(tmp_path / "ds", {"a.jpg": ["Dent", "Scratch", "Dent"], "b.jpg": [], "c.jpg": ["Corrosion"]})
    labels = build.load_labels(root)

    assert labels["a.jpg"]["labels"] == ["Dent", "Scratch"]
    assert labels["b.jpg"]["labels"] == []
    assert labels["c.jpg"]["labels"] == ["Corrosion"]
    assert labels["a.jpg"]["image"] == str(root / "File1" / "img" / "a.jpg")


def test_rejects_unknown_damage_class(tmp_path):
    root = make_dataset(tmp_path / "ds", {"a.jpg": ["Headlight"]})
    with pytest.raises(ValueError):
        build.load_labels(root)


def test_assigns_split_deterministically():
    names = [f"img_{i}.jpg" for i in range(200)]
    first = build.make_split(names)
    again = build.make_split(list(reversed(names)))

    assert first == again
    assert 0.45 < len(first["dev"]) / len(names) < 0.75


def test_never_puts_same_image_in_both_splits():
    split = build.make_split([f"img_{i}.jpg" for i in range(300)])

    assert not set(split["dev"]) & set(split["test"])
    assert len(split["dev"]) + len(split["test"]) == 300


def test_matches_finetune_split_rule():
    # finetune/export_dataset.py: sha256(nombre)[:8] % 100 < 60 -> dev
    names = [f"Car damages {i}.jpg" for i in range(100)]
    split = build.make_split(names)
    for name in names:
        expected_dev = int(hashlib.sha256(name.encode("utf-8")).hexdigest()[:8], 16) % 100 < 60
        assert (name in split["dev"]) == expected_dev


def test_build_writes_labels_and_keeps_existing_split(tmp_path):
    root = make_dataset(tmp_path / "ds", {"a.jpg": ["Dent"], "b.jpg": ["Cracked"], "c.jpg": []})
    out = tmp_path / "out"
    build.build(root, out)
    lines = [json.loads(l) for l in (out / "labels.jsonl").read_text(encoding="utf-8").splitlines()]
    split = json.loads((out / "split.json").read_text(encoding="utf-8"))

    assert [l["image_id"] for l in lines] == ["a.jpg", "b.jpg", "c.jpg"]
    assert sorted(split["dev"] + split["test"]) == ["a.jpg", "b.jpg", "c.jpg"]

    frozen = {"rule": split["rule"], "dev": ["a.jpg", "b.jpg", "c.jpg"], "test": []}
    (out / "split.json").write_text(json.dumps(frozen), encoding="utf-8")
    build.build(root, out)
    assert json.loads((out / "split.json").read_text(encoding="utf-8")) == frozen


def test_rejects_same_image_name_in_two_folders(tmp_path):
    root = make_dataset(tmp_path / "ds", {"a.jpg": ["Dent"]})
    (root / "File2" / "ann").mkdir(parents=True)
    (root / "File2" / "ann" / "a.jpg.json").write_text(json.dumps({"objects": []}), encoding="utf-8")
    with pytest.raises(ValueError, match="a.jpg"):
        build.load_labels(root)


@pytest.mark.parametrize("dev,test", [
    (["a.jpg"], []),
    (["a.jpg", "b.jpg", "unknown.jpg"], []),
    (["a.jpg", "a.jpg"], ["b.jpg"]),
    (["a.jpg"], ["b.jpg", "b.jpg"]),
    (["a.jpg", "b.jpg"], ["a.jpg"]),
])
def test_rejects_invalid_existing_split_without_rewriting_labels(tmp_path, dev, test):
    root = make_dataset(tmp_path / "ds", {"a.jpg": [], "b.jpg": []})
    out = tmp_path / "out"
    out.mkdir()
    (out / "split.json").write_text(json.dumps({"dev": dev, "test": test}), encoding="utf-8")
    labels_path = out / "labels.jsonl"
    labels_path.write_text("original\n", encoding="utf-8")

    rejected = False
    try:
        build.build(root, out)
    except ValueError:
        rejected = True
    assert rejected
    assert labels_path.read_text(encoding="utf-8") == "original\n"


def test_versioned_split_covers_all_versioned_labels():
    labels = [json.loads(line)["image_id"] for line in (ROOT / "data" / "labels.jsonl").read_text(encoding="utf-8").splitlines()]
    split = json.loads((ROOT / "data" / "split.json").read_text(encoding="utf-8"))
    assert (len(labels), len(split["dev"]), len(split["test"])) == (814, 491, 323)
    assert len(set(labels)) == len(labels)
    assert len(set(split["dev"] + split["test"])) == len(labels)
    assert set(split["dev"] + split["test"]) == set(labels)
