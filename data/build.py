"""Arma data/labels.jsonl y data/split.json desde el dataset de daños de Humans in the Loop.

Uso: uv run python data/build.py [--root "data/raw/Car parts dataset"] [--out data]

- labels.jsonl: una línea por imagen con las clases de daño presentes según sus polígonos.
- split.json: 60 % dev / 40 % test con sha256(nombre)[:8] % 100 < 60 -> dev, la misma regla que
  finetune/export_dataset.py. Si ya existe, no se toca: el split queda fijo antes de la primera corrida.
"""
import argparse
import hashlib
import json
from pathlib import Path

# Las 8 clases del dataset; las mismas que core/taxonomy.py (HACK-002).
DAMAGES = ("Broken part", "Corrosion", "Cracked", "Dent", "Flaking", "Missing part", "Paint chip", "Scratch")
RULE = "sha256(nombre)[:8] % 100 < 60 -> dev"


def bucket(text):
    return int(hashlib.sha256(text.encode("utf-8")).hexdigest()[:8], 16) % 100


def make_split(names):
    names = sorted(set(names))
    return {"rule": RULE, "dev": [n for n in names if bucket(n) < 60], "test": [n for n in names if bucket(n) >= 60]}


def load_labels(root):
    root = Path(root)
    meta = json.loads((root / "meta.json").read_text(encoding="utf-8"))
    classes = sorted(c["title"] for c in meta["classes"])
    if classes != sorted(DAMAGES):
        raise ValueError(f"{root} no es la carpeta de daños (clases: {classes}); en el espejo de HF es 'Car parts dataset'")
    labels = {}
    for ann in sorted(root.glob("*/ann/*.json")):
        name = ann.name[: -len(".json")]
        found = sorted({o["classTitle"] for o in json.loads(ann.read_text(encoding="utf-8")).get("objects", [])})
        unknown = set(found) - set(DAMAGES)
        if unknown:
            raise ValueError(f"{ann}: clases fuera de la taxonomía {sorted(unknown)}")
        if name in labels:  # image_id es el nombre: dos carpetas con el mismo se pisarían en silencio
            raise ValueError(f"{ann}: nombre de imagen repetido, ya está en {labels[name]['image']}")
        labels[name] = {"image": str(ann.parent.parent / "img" / name), "labels": found}
    return labels


def build(root, out_dir):
    labels = load_labels(root)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    split_path = out / "split.json"
    if split_path.exists():
        split = json.loads(split_path.read_text(encoding="utf-8"))
        names = split["dev"] + split["test"]
        if len(names) != len(set(names)) or set(names) != set(labels):
            raise ValueError(f"{split_path} no contiene cada imagen etiquetada exactamente una vez")
    else:
        split = make_split(labels)
        split_path.write_text(json.dumps(split, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    with open(out / "labels.jsonl", "w", encoding="utf-8") as fh:
        for name in sorted(labels):
            fh.write(json.dumps({"image_id": name, **labels[name]}, ensure_ascii=False) + "\n")
    return {"images": len(labels), "dev": len(split["dev"]), "test": len(split["test"])}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="labels.jsonl y split.json del dataset de daños")
    parser.add_argument("--root", default="data/raw/Car parts dataset")
    parser.add_argument("--out", default="data")
    args = parser.parse_args()
    print(build(args.root, args.out))
