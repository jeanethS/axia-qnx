"""Fine-tuning de gpt-4.1-mini en la API de OpenAI con las imágenes dev_train.

Uso: uv run python finetune/openai_ft.py build   -> finetune/data/openai_train.jsonl
     uv run python finetune/openai_ft.py start   -> sube el archivo y lanza el job
"""
import base64
import io
import json
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
IMG_ROOT = ROOT / "data" / "raw" / "Car parts dataset"
DATA = ROOT / "finetune" / "data"
SIDE = 512
BASE = "gpt-4.1-mini-2025-04-14"


def data_url(path):
    img = Image.open(path).convert("RGB")
    img.thumbnail((SIDE, SIDE))
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=85)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def to_openai(row):
    user, assistant = row["messages"]
    text = next(c["text"] for c in user["content"] if c["type"] == "text")
    answer = next(c["text"] for c in assistant["content"] if c["type"] == "text")
    return {"messages": [
        {"role": "user", "content": [{"type": "text", "text": text},
                                     {"type": "image_url", "image_url": {"url": data_url(IMG_ROOT / row["image"])}}]},
        {"role": "assistant", "content": answer}]}


def build():
    rows = [json.loads(l) for l in (DATA / "train.jsonl").read_text().splitlines() if l.strip()]
    assert all(r["split"] == "dev" for r in rows), "solo dev"
    out = DATA / "openai_train.jsonl"
    with open(out, "w") as fh:
        for r in rows:
            fh.write(json.dumps(to_openai(r)) + "\n")
    print(out, len(rows), f"{out.stat().st_size / 1e6:.1f} MB")


def start():
    from dotenv import load_dotenv
    from openai import OpenAI

    load_dotenv(ROOT / ".env")
    client = OpenAI()
    f = client.files.create(file=open(DATA / "openai_train.jsonl", "rb"), purpose="fine-tune")
    job = client.fine_tuning.jobs.create(model=BASE, training_file=f.id, suffix="deus-danos",
                                         method={"type": "supervised",
                                                 "supervised": {"hyperparameters": {"n_epochs": 2}}})
    print(job.id, job.status)


if __name__ == "__main__":
    {"build": build, "start": start}[sys.argv[1]]()
