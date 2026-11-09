"""Inspector: foto → hallazgos (pieza, daño, confianza), precio por renglón y descuento total.

Uso: uv run python inspector/run.py --version v1 --image FOTO [--standard versions/estandar.json]
     [--model MODELO] [--max-tokens N] [--local-first]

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


def count_tokens(parse, record):
    """Envuelve chat.completions.parse y le pasa a record los tokens que reporta el proveedor (0 si no reporta)."""
    async def counted(**kwargs):
        response = await parse(**kwargs)
        record(getattr(getattr(response, "usage", None), "total_tokens", 0) or 0)
        return response

    return counted


def model_params(model_id, max_tokens, seed=None):
    """Los modelos gpt-5.x y o-series rechazan max_tokens y piden max_completion_tokens; el tope es el mismo.

    seed es mejor esfuerzo: el proveedor no promete la misma respuesta con la misma semilla.
    """
    key = "max_completion_tokens" if model_id.startswith(("gpt-5", "o1", "o3", "o4")) else "max_tokens"
    return {key: max_tokens} if seed is None else {key: max_tokens, "seed": seed}


def openai_client_args():
    """Key de OpenAI, o un modelo local compatible con OPENAI_BASE_URL (Ollama no pide key)."""
    args = {"api_key": os.environ.get("OPENAI_API_KEY") or "local"}
    if os.environ.get("OPENAI_BASE_URL"):
        args["base_url"] = os.environ["OPENAI_BASE_URL"]
    return args


class StrandsVisionClient:
    """Inspector como strands.Agent con OpenAIModel y salida estructurada InspectionResult."""

    def __init__(self, prompt, image_path_for, model_id, max_tokens, client_args=None):
        from contextlib import asynccontextmanager

        from strands import Agent
        from strands.models.openai import OpenAIModel

        outer = self

        class CountingModel(OpenAIModel):
            # strands descarta response.usage en structured_output; se lee aquí, en el cliente de cada petición.
            # Depende de _get_client, que es privado: si strands lo cambia, tokens vuelve a 0 y el test de humo avisa.
            @asynccontextmanager
            async def _get_client(self):
                async with super()._get_client() as client:
                    completions = client.beta.chat.completions
                    completions.parse = count_tokens(completions.parse, outer._add_tokens)
                    yield client

        model = CountingModel(client_args=client_args or openai_client_args(), model_id=model_id,
                              params=model_params(model_id, max_tokens))
        self.agent = Agent(model=model, system_prompt=prompt, callback_handler=None)
        self.image_path_for = image_path_for
        self.model_id, self.max_tokens, self.last_tokens = model_id, max_tokens, 0

    def _add_tokens(self, tokens):
        self.last_tokens += tokens

    def set_seed(self, seed):
        self.agent.model.update_config(params=model_params(self.model_id, self.max_tokens, seed))

    def inspect(self, image_id):
        path = Path(self.image_path_for(image_id))
        image = {"image": {"format": IMAGE_FORMATS[path.suffix.lower()], "source": {"bytes": path.read_bytes()}}}
        from openai import LengthFinishReasonError

        self.last_tokens = 0
        for attempt in (1, 2):
            self.agent.messages.clear()
            try:
                result = self.agent.structured_output(InspectionResult, [{"text": f"image_id: {image_id}"}, image])
                break
            except LengthFinishReasonError:  # el modelo se cicló hasta max_tokens; un reintento suele bastar
                if attempt == 2:
                    raise
        return result.model_copy(update={"image_id": image_id})


class FallbackClient:
    """Cadena optativa del demo; no se usa en las corridas de eval."""

    def __init__(self, clients):
        if not clients:
            raise ValueError("La cadena necesita al menos un modelo")
        self.clients, self.answered_by, self.attempts = list(clients), None, []

    def inspect(self, image_id):
        from openai import APIConnectionError, APIStatusError

        self.answered_by, self.attempts = None, []
        for name, client in self.clients:
            try:
                result = InspectionResult.model_validate(client.inspect(image_id))
            except Exception as exc:
                self.attempts.append({"model": name, "error_type": type(exc).__name__})
                retryable = isinstance(exc, (TimeoutError, ConnectionError, APIConnectionError)) or (
                    isinstance(exc, APIStatusError) and (exc.status_code == 429 or 500 <= exc.status_code < 600)
                )
                if not retryable:
                    raise
                error = exc
                continue
            self.attempts.append({"model": name, "error_type": None})
            self.answered_by = name
            return result
        raise error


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
    parser.add_argument("--local-first", action="store_true",
                        help="demo: intenta primero el modelo local (LOCAL_MODEL en LOCAL_BASE_URL) y, si falla, --model")
    args = parser.parse_args()

    image = Path(args.image)
    prompt = build_prompt(ROOT / "versions" / args.version, args.standard)
    client = StrandsVisionClient(prompt, lambda _id: image, args.model, args.max_tokens)
    if args.local_first:
        local_model = os.environ.get("LOCAL_MODEL", "qwen3-vl:2b-instruct")
        local_args = {"api_key": "local", "base_url": os.environ.get("LOCAL_BASE_URL", "http://localhost:11434/v1")}
        local = StrandsVisionClient(prompt, lambda _id: image, local_model, args.max_tokens, client_args=local_args)
        client = FallbackClient([(f"local {local_model}", local), (f"nube {args.model}", client)])
    view = dev_view(load_prices(ROOT / "data" / "precios.csv"))
    if not args.local_first:
        print(inspect_image(image.name, client, view).model_dump_json(indent=2))
        return
    try:
        result = inspect_image(image.name, client, view)
    except Exception:
        result = None
    failures = [attempt for attempt in client.attempts if attempt["error_type"]]
    print(json.dumps({"attempted_models": [attempt["model"] for attempt in client.attempts],
                      "effective_model": client.answered_by,
                      "fallback_reason": failures[-1] if failures else None}), file=sys.stderr)
    if result is None:
        raise SystemExit(1)
    print(result.model_dump_json(indent=2))


if __name__ == "__main__":
    main()
