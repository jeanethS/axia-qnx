"""Inspector: foto → hallazgos (pieza, daño, confianza), precio por renglón y descuento total.

Uso: uv run python inspector/run.py --version v1 --image FOTO [--standard versions/estandar.json]
     [--model MODELO] [--max-tokens N]

El modelo solo detecta y propone precio; el precio de tabla y el descuento los pone el código (pricing.py), y solo
con las filas dev de data/precios.csv.
"""
import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.schemas import InspectionResult  # noqa: E402
from data.prices import dev_view, load_prices  # noqa: E402
from inspector.pricing import apply_prices  # noqa: E402

IMAGE_FORMATS = {".jpg": "jpeg", ".jpeg": "jpeg", ".png": "png", ".webp": "webp", ".gif": "gif"}


def load_lessons(standard_path):
    if not standard_path or not Path(standard_path).exists():
        return []
    data = json.loads(Path(standard_path).read_text(encoding="utf-8"))
    return data.get("lessons", []) if isinstance(data, dict) else data


def build_prompt(version_dir, standard_path):
    prompt = (Path(version_dir) / "prompt.md").read_text(encoding="utf-8").rstrip() + "\n"
    lessons = load_lessons(standard_path)
    if lessons:
        prompt += "\nLecciones del estándar (aplícalas antes de responder):\n"
        prompt += "".join(f"- [{l['id']}] Cuando {l['when']}: {l['then']}\n" for l in lessons)
    return prompt


def model_params(model_id, max_tokens):
    """Los modelos gpt-5.x y o-series rechazan max_tokens y piden max_completion_tokens; el tope es el mismo."""
    key = "max_completion_tokens" if model_id.startswith(("gpt-5", "o1", "o3", "o4")) else "max_tokens"
    return {key: max_tokens}


def openai_client_args():
    """Key de OpenAI, o un modelo local compatible con OPENAI_BASE_URL (Ollama no pide key)."""
    args = {"api_key": os.environ.get("OPENAI_API_KEY") or "local"}
    if os.environ.get("OPENAI_BASE_URL"):
        args["base_url"] = os.environ["OPENAI_BASE_URL"]
    return args


class StrandsVisionClient:
    """Inspector como strands.Agent con OpenAIModel y salida estructurada InspectionResult."""

    def __init__(self, prompt, image_path_for, model_id, max_tokens):
        from strands import Agent
        from strands.models.openai import OpenAIModel

        model = OpenAIModel(client_args=openai_client_args(), model_id=model_id,
                            params=model_params(model_id, max_tokens))
        self.agent = Agent(model=model, system_prompt=prompt, callback_handler=None)
        self.image_path_for = image_path_for

    def inspect(self, image_id):
        path = Path(self.image_path_for(image_id))
        image = {"image": {"format": IMAGE_FORMATS[path.suffix.lower()], "source": {"bytes": path.read_bytes()}}}
        from openai import LengthFinishReasonError

        for attempt in (1, 2):
            self.agent.messages.clear()
            try:
                result = self.agent.structured_output(InspectionResult, [{"text": f"image_id: {image_id}"}, image])
                break
            except LengthFinishReasonError:  # el modelo se cicló hasta max_tokens; un reintento suele bastar
                if attempt == 2:
                    raise
        return result.model_copy(update={"image_id": image_id})


def inspect_image(image_id, client, view):
    result = InspectionResult.model_validate(client.inspect(image_id).model_dump())
    return apply_prices(result, dev_view(view))


def main():
    from dotenv import load_dotenv

    load_dotenv(ROOT / ".env")
    parser = argparse.ArgumentParser(description="Inspector de daños por foto")
    parser.add_argument("--version", default="v1")
    parser.add_argument("--image", required=True)
    parser.add_argument("--standard", default=None)
    parser.add_argument("--model", default=os.environ.get("INSPECTOR_MODEL", "gpt-4.1-mini"))
    parser.add_argument("--max-tokens", type=int, default=int(os.environ.get("INSPECTOR_MAX_TOKENS", "1500")))
    args = parser.parse_args()

    image = Path(args.image)
    prompt = build_prompt(ROOT / "versions" / args.version, args.standard)
    client = StrandsVisionClient(prompt, lambda _id: image, args.model, args.max_tokens)
    view = dev_view(load_prices(ROOT / "data" / "precios.csv"))
    print(inspect_image(image.name, client, view).model_dump_json(indent=2))


if __name__ == "__main__":
    main()
