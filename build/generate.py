"""Builder: genera el sucesor (versions/v2/) a partir de la versión anterior y del estándar de lecciones.

Uso:
  uv run python build/generate.py [--standard versions/estandar.json] [--base versions/v1] [--out versions/v2]
                                  [--builder llm|template] [--model M] [--max-tokens N]
  uv run python build/generate.py --ablate L07 [--out versions/v2]

- llm: un strands.Agent reescribe prompt.md, checklist.md y price_rules.md con la única herramienta
  write_version_file; el código valida que cada lección quede citada como [Lxx] y es el único que escribe a disco,
  siempre dentro de --out.
- template: el mismo resultado armado por código, sin modelo (respaldo y pruebas).
- --ablate L07: copia los archivos de --out a --out/ablations/L07/ con cada renglón que cita [L07] cambiado por
  texto neutro del mismo largo, para medir el efecto de esa lección sin cambiar el tamaño del contexto.
"""
import argparse
import hashlib
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FILES = ("prompt.md", "checklist.md", "price_rules.md")
LESSON_TAG = re.compile(r"\[L\w+\]")
NEUTRAL = "- renglón neutro sin instrucción "

BUILDER_PROMPT = """Construyes la siguiente versión de un inspector de daños de autos.
Recibes el prompt de la versión anterior y las lecciones que el sistema aprendió de sus errores en casos dev.
Escribe tres archivos con la herramienta write_version_file:
- prompt.md: el prompt anterior completo, más una sección "Reglas del estándar" con un renglón por lección.
- checklist.md: lista de verificación por zona del auto con las lecciones de kind "detect".
- price_rules.md: reglas de precio con las lecciones de kind "price" (si no hay, escribe "Sin reglas de precio.").
Cada renglón que venga de una lección empieza con su id entre corchetes, por ejemplo [L07], y va en un solo renglón.
No agregues reglas que no vengan de una lección. No menciones ids de imágenes."""


def _one_line(text):
    return " ".join(str(text).split())


def lesson_line(lesson):
    return f"- [{lesson['id']}] Cuando {_one_line(lesson['when'])}: {_one_line(lesson['then'])}"


def generate_from_template(base_prompt, lessons):
    rules = "\n".join(lesson_line(l) for l in lessons)
    detect = [l for l in lessons if l["kind"] == "detect"]
    price = [l for l in lessons if l["kind"] == "price"]
    return {
        "prompt.md": base_prompt.rstrip() + "\n\n## Reglas del estándar\n" + rules + "\n",
        "checklist.md": "# Checklist de detección\n" + "".join(f"- [ ] {lesson_line(l)[2:]}\n" for l in detect),
        "price_rules.md": "# Reglas de precio\n" + ("".join(lesson_line(l) + "\n" for l in price) or "Sin reglas de precio.\n"),
    }


def validate_generated(files, lessons):
    missing_files = [f for f in FILES if not files.get(f, "").strip()]
    if missing_files:
        raise ValueError(f"faltan archivos: {missing_files}")
    text = "\n".join(files.values())
    missing = [l["id"] for l in lessons if f"[{l['id']}]" not in text]
    if missing:
        raise ValueError(f"lecciones sin citar en la versión generada: {missing}")


def _neutral(length):
    return (NEUTRAL * (length // len(NEUTRAL) + 1))[:length]


def ablate_files(files, lesson_id):
    tag = f"[{lesson_id}]"
    if not any(tag in content for content in files.values()):
        raise ValueError(f"{lesson_id} no aparece en la versión generada")
    out = {}
    for name, content in files.items():
        lines, indent, blank = [], None, False  # indent: sangría del renglón que abrió la lección
        for line in content.split("\n"):
            depth = len(line) - len(line.lstrip())
            if tag in line:
                indent = depth
            elif indent is not None and line.strip():
                # Sigue dentro: continuación o cualquier renglón más sangrado, aun después de una línea vacía.
                # Sale con otra lección, con una viñeta, título o tabla al mismo nivel o menor, o con un
                # párrafo nuevo (texto tras línea vacía) al mismo nivel o menor.
                opens = line.lstrip().startswith(("-", "*", "#", "|"))
                if LESSON_TAG.search(line) or (depth <= indent and (opens or blank)):
                    indent = None
            blank = not line.strip()
            lines.append(_neutral(len(line)) if indent is not None and line.strip() else line)
        out[name] = "\n".join(lines)
    return out


def safe_write(root, relpath, content):
    root = Path(root).resolve()
    rel = Path(relpath)
    target = (root / rel).resolve()
    if rel.is_absolute() or root not in target.parents:
        raise ValueError(f"ruta fuera de {root}: {relpath}")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    return target


def generate_with_llm(base_prompt, lessons, model_id, max_tokens):
    from strands import Agent, tool
    from strands.models.openai import OpenAIModel

    from inspector.run import model_params

    files = {}

    @tool
    def write_version_file(name: str, content: str) -> str:
        """Escribe un archivo de la versión nueva. name es prompt.md, checklist.md o price_rules.md."""
        if name not in FILES:
            return f"rechazado: solo se puede escribir {', '.join(FILES)}"
        files[name] = content
        return "ok"

    model = OpenAIModel(client_args={"api_key": os.environ["OPENAI_API_KEY"]}, model_id=model_id,
                        params=model_params(model_id, max_tokens))
    agent = Agent(model=model, tools=[write_version_file], system_prompt=BUILDER_PROMPT, callback_handler=None)
    agent(json.dumps({"prompt_anterior": base_prompt, "lecciones": lessons}, ensure_ascii=False))
    validate_generated(files, lessons)
    return files


def load_lessons(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return data.get("lessons", []) if isinstance(data, dict) else data


def main():
    from dotenv import load_dotenv

    load_dotenv(ROOT / ".env")
    parser = argparse.ArgumentParser(description="Genera la versión sucesora desde el estándar")
    parser.add_argument("--standard", default="versions/estandar.json")
    parser.add_argument("--base", default="versions/v1")
    parser.add_argument("--out", default="versions/v2")
    parser.add_argument("--builder", choices=["llm", "template"], default="llm")
    parser.add_argument("--model", default=os.environ.get("INSPECTOR_MODEL", "gpt-4.1-mini"))
    parser.add_argument("--max-tokens", type=int, default=int(os.environ.get("BUILDER_MAX_TOKENS", "4000")))
    parser.add_argument("--ablate", default=None, help="id de la lección a neutralizar sobre la versión ya generada")
    args = parser.parse_args()
    out = Path(args.out)

    if args.ablate:
        files = {name: (out / name).read_text(encoding="utf-8") for name in FILES}
        for name, content in ablate_files(files, args.ablate).items():
            safe_write(out, f"ablations/{args.ablate}/{name}", content)
        print(f"{out}/ablations/{args.ablate}/")
        return

    lessons = load_lessons(args.standard)
    base_prompt = (Path(args.base) / "prompt.md").read_text(encoding="utf-8")
    if args.builder == "llm":
        files = generate_with_llm(base_prompt, lessons, args.model, args.max_tokens)
    else:
        files = generate_from_template(base_prompt, lessons)
    for name, content in files.items():
        safe_write(out, name, content)
    manifest = {
        "parent": Path(args.base).name,
        "builder": args.builder,
        "model": args.model if args.builder == "llm" else None,
        "standard_sha256": hashlib.sha256(Path(args.standard).read_bytes()).hexdigest(),
        "lessons": [l["id"] for l in lessons],
    }
    safe_write(out, "manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    print(f"{out}/ · {len(lessons)} lecciones · builder {args.builder}")


if __name__ == "__main__":
    main()
