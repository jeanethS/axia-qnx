"""Exporta train.jsonl y dev.jsonl desde el dataset de daños de Humans in the Loop.

Solo sale dev: test se queda fuera para el eval sellado.
Uso: python finetune/export_dataset.py --root "<carpeta con meta.json>" [--write-split]
"""
import argparse
import hashlib
import json
from pathlib import Path

DAMAGES = ["Broken part", "Corrosion", "Cracked", "Dent", "Flaking", "Missing part", "Paint chip", "Scratch"]
PROMPT = (
    "Lista los daños visibles en este auto. Responde solo JSON con la forma "
    '{"danos": [...]}, usando solo estas clases: ' + ", ".join(DAMAGES) + ". Si no hay daño, lista vacía."
)


def bucket(text):
    return int(hashlib.sha256(text.encode("utf-8")).hexdigest()[:8], 16) % 100


def make_split(names):
    """Regla del spec: 60% dev / 40% test por hash del nombre de archivo."""
    dev = sorted(n for n in names if bucket(n) < 60)
    test = sorted(n for n in names if bucket(n) >= 60)
    return {"rule": "sha256(nombre)[:8] % 100 < 60 -> dev", "dev": dev, "test": test}


def load_labels(root):
    if not (root / "meta.json").exists():
        raise SystemExit(f"{root} no tiene meta.json; --root es la carpeta del dataset de daños")
    meta = json.loads((root / "meta.json").read_text(encoding="utf-8"))
    classes = sorted(c["title"] for c in meta["classes"])
    if classes != DAMAGES:
        raise SystemExit(f"{root} no es la carpeta de daños (clases: {classes}). En el espejo de HF está en 'Car parts dataset'.")
    labels = {}
    for ann in sorted(root.glob("*/ann/*.json")):
        name = ann.name[: -len(".json")]
        objects = json.loads(ann.read_text(encoding="utf-8")).get("objects", [])
        found = {o["classTitle"] for o in objects}
        unknown = found - set(DAMAGES)
        if unknown:
            raise SystemExit(f"{ann}: clases desconocidas {unknown}")
        labels[name] = {"image": str((ann.parent.parent / "img" / name).relative_to(root)), "labels": sorted(found)}
    return labels


def row(name, item, subset):
    answer = json.dumps({"danos": item["labels"]}, ensure_ascii=False)
    return {
        "task_id": name, "split": "dev", "subset": subset, "image": item["image"], "labels": item["labels"],
        "messages": [
            {"role": "user", "content": [{"type": "image"}, {"type": "text", "text": PROMPT}]},
            {"role": "assistant", "content": [{"type": "text", "text": answer}]},
        ],
    }


def export(root, split_path, out_dir, write_split=False):
    labels = load_labels(root)
    if split_path.exists():
        split = json.loads(split_path.read_text(encoding="utf-8"))
    elif write_split:
        split = make_split(labels)
        split_path.parent.mkdir(parents=True, exist_ok=True)
        split_path.write_text(json.dumps(split, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    else:
        raise SystemExit(f"Falta {split_path}. Usa --write-split solo si el equipo no lo ha fijado.")
    dev, test = set(split["dev"]), set(split["test"])
    if dev & test:
        raise SystemExit("split.json tiene imágenes en dev y test a la vez")
    missing = dev - set(labels)
    if missing:
        raise SystemExit(f"{len(missing)} imágenes de dev sin anotación, por ejemplo {sorted(missing)[0]}")
    out_dir.mkdir(parents=True, exist_ok=True)
    counts = {}
    with open(out_dir / "train.jsonl", "w", encoding="utf-8") as train, open(out_dir / "dev.jsonl", "w", encoding="utf-8") as select:
        for name in sorted(dev):
            subset = "dev_select" if bucket("select:" + name) < 25 else "dev_train"
            (select if subset == "dev_select" else train).write(json.dumps(row(name, labels[name], subset), ensure_ascii=False) + "\n")
            counts[subset] = counts.get(subset, 0) + 1
    return counts


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--root", type=Path, required=True)
    p.add_argument("--split", type=Path, default=Path("data/split.json"))
    p.add_argument("--out", type=Path, default=Path("finetune/data"))
    p.add_argument("--write-split", action="store_true")
    a = p.parse_args()
    print(export(a.root, a.split, a.out, a.write_split))
