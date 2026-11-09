"""Auditor: convierte los errores del inspector en casos dev en lecciones del estándar (versions/estandar.json).

La señal la calcula el código, no el modelo:
- detect / missed: una clase de la etiqueta que el inspector no reportó.
- detect / invented: una clase que reportó y no está en la etiqueta.
- price: el precio que propuso el modelo se aleja más de PRICE_TOLERANCE de la fila dev de la tabla.
El escritor de lecciones (strands.Agent con structured_output, o template_writer sin modelo) solo redacta.
merge_lessons descarta lecciones que citan ids fuera de dev, no duplica y respeta el tope de tokens.

Uso en el loop:
    standard = audit(cases, load_standard(path), dev_ids, view, writer=llm_writer(model, max_tokens), round_=1)
    save_standard(path, standard)
cases: [{"image_id", "raw": InspectionResult antes de apply_prices, "expected": [clases]}]
"""
import json
import os
from collections import defaultdict
from pathlib import Path

from pydantic import BaseModel

from core.schemas import Lesson

PRICE_TOLERANCE = 0.3
TOKEN_CAP = 2000


def estimate_tokens(standard):
    """Aproximación de 4 caracteres por token sobre el JSON del estándar."""
    return len(json.dumps(standard, ensure_ascii=False)) // 4


def find_errors(case, view):
    image_id, raw, expected = case["image_id"], case["raw"], set(case["expected"])
    predicted = {f.damage for f in raw.findings}
    errors = [{"kind": "detect", "type": "missed", "damage": d, "image_id": image_id} for d in sorted(expected - predicted)]
    errors += [{"kind": "detect", "type": "invented", "damage": d, "image_id": image_id} for d in sorted(predicted - expected)]
    table = {(r["pieza"], r["daño"]): r["costo_mxn"] for r in view}
    for f in raw.findings:
        cost = table.get((f.part, f.damage))
        if cost and abs(f.price_mxn - cost) / cost > PRICE_TOLERANCE:
            errors.append({"kind": "price", "part": f.part, "damage": f.damage, "proposed": f.price_mxn,
                           "table": cost, "image_id": image_id})
    return errors


def template_writer(errors, standard, round_):
    """Lecciones sin modelo: una por clase omitida o inventada y una por combinación con precio errado."""
    groups = defaultdict(list)
    for e in errors:
        key = (e["kind"], e.get("type"), e.get("damage"), e.get("part"))
        groups[key].append(e)
    lessons = []
    for (kind, typ, damage, part), items in groups.items():
        ids = sorted({e["image_id"] for e in items})
        if kind == "detect" and typ == "missed":
            when, then = f"la foto puede mostrar {damage}", f"revisar de forma explícita si hay {damage} antes de descartarlo"
        elif kind == "detect":
            when, then = f"dudas si hay {damage}", f"reportar {damage} solo si es claramente visible"
        else:
            table = items[0]["table"]
            when, then = f"el daño es {damage} en {part}", f"proponer un precio cercano a {table} MXN, el costo de la tabla"
        lessons.append({"id": "", "when": when, "then": then, "evidence": ids, "round": round_, "kind": kind})
    return lessons


class LessonBatch(BaseModel):
    lessons: list[Lesson]


AUDITOR_PROMPT = """Eres el auditor de un inspector de daños de autos. Recibes los errores que cometió en casos dev,
ya medidos contra las etiquetas, y las lecciones que ya existen. Escribe lecciones nuevas y generales:
- when: la situación visible en la foto en la que aplica (sin mencionar etiquetas ni ids).
- then: qué debe hacer distinto el inspector.
- evidence: los image_id de los errores que la sostienen, copiados tal cual.
- kind: "detect" para errores de detección, "price" para errores de precio.
No repitas lecciones existentes. Si un error no deja una regla general, no escribas lección."""


def llm_writer(model_id, max_tokens):
    from strands import Agent
    from strands.models.openai import OpenAIModel

    model = OpenAIModel(client_args={"api_key": os.environ["OPENAI_API_KEY"]}, model_id=model_id,
                        params={"max_tokens": max_tokens})

    def write(errors, standard, round_):
        agent = Agent(model=model, system_prompt=AUDITOR_PROMPT, callback_handler=None)
        payload = {"errores": errors, "lecciones_existentes": standard.get("lessons", []), "ronda": round_}
        batch = agent.structured_output(LessonBatch, json.dumps(payload, ensure_ascii=False))
        return [{**l.model_dump(), "round": round_} for l in batch.lessons]

    return write


def _norm(text):
    return " ".join(str(text).lower().split())


def merge_lessons(standard, lessons, dev_ids, token_cap=TOKEN_CAP):
    current = [dict(l) for l in standard.get("lessons", [])]
    seen = {(_norm(l["when"]), _norm(l["then"])) for l in current}
    used = {l["id"] for l in current}
    rejected = []
    for lesson in lessons:
        key = (_norm(lesson["when"]), _norm(lesson["then"]))
        if key in seen:
            continue
        if not lesson.get("evidence") or not set(lesson["evidence"]) <= set(dev_ids):
            rejected.append(lesson)
            continue
        new = dict(lesson)
        if not new.get("id") or new["id"] in used:
            n = len(used) + 1
            while f"L{n:02d}" in used:
                n += 1
            new["id"] = f"L{n:02d}"
        Lesson.model_validate(new)
        if estimate_tokens({"lessons": current + [new]}) > token_cap:
            rejected.append(lesson)
            continue
        current.append(new)
        seen.add(key)
        used.add(new["id"])
    return {"lessons": current}, rejected


def audit(cases, standard, dev_ids, view, writer, round_):
    outside = sorted({c["image_id"] for c in cases} - set(dev_ids))
    if outside:
        raise ValueError(f"el auditor solo recibe casos dev; recibió {outside[:3]}")
    errors = [e for c in cases for e in find_errors(c, view)]
    if not errors:
        return standard
    merged, _ = merge_lessons(standard, writer(errors, standard, round_), dev_ids)
    return merged


def load_standard(path):
    path = Path(path)
    if not path.exists():
        return {"lessons": []}
    data = json.loads(path.read_text(encoding="utf-8"))
    return data if isinstance(data, dict) else {"lessons": data}


def save_standard(path, standard):
    Path(path).write_text(json.dumps(standard, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
