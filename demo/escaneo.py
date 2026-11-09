"""Pre-inspección del dueño: varias fotos del auto, un dictamen y un rango de oferta estimada.

Uso: uv run python demo/escaneo.py --cotizacion 250000 FOTO [FOTO ...] [--version v1] [--voz] [--play]

La cotización es la que da Kavak en línea; se teclea a mano. El sistema no valúa el auto: solo resta el costo de
los daños que ve. El rango va de restar todos los daños (con precios de tabla y propuestos por el modelo) a restar
solo los que tienen precio de tabla. Es un estimado, no una oferta. Ver docs/journey-dueno.md.
"""
import argparse
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
for path in (str(ROOT), str(HERE)):
    if path not in sys.path:
        sys.path.insert(0, path)

from core.schemas import InspectionResult  # noqa: E402
from voz import dictamen_text, speak  # noqa: E402


def consolidate(results):
    """Un dictamen para todo el auto: el mismo daño visto en dos fotos cuenta una vez.
    ponytail: la taxonomía no distingue lado, así que dos puertas delanteras rayadas cuentan como una."""
    best = {}
    for result in results:
        for f in result.findings:
            key = (f.part, f.damage)
            if key not in best or f.confidence > best[key].confidence:
                best[key] = f
    findings = list(best.values())
    return InspectionResult(image_id="auto", findings=findings, discount_mxn=sum(f.price_mxn for f in findings))


def estimate(quote, car):
    """(mínimo, máximo) de la oferta estimada."""
    table = sum(f.price_mxn for f in car.findings if f.price_source == "tabla")
    return max(0, round(quote - car.discount_mxn)), max(0, round(quote - table))


def summary_text(quote, car, photos):
    text = f"Tu cotización es de {quote:.0f} pesos. En {photos} {'foto' if photos == 1 else 'fotos'} "
    n = len(car.findings)
    if n:
        low, high = estimate(quote, car)
        text += f"vi {n} {'daño' if n == 1 else 'daños'}. Por esos daños, espera entre {low} y {high} pesos. "
    else:
        text += "no vi daños. "
    return text + "Es un estimado: el precio lo fija la inspección."


def main():
    from dotenv import load_dotenv

    from data.prices import dev_view, load_prices
    from inspector.run import StrandsVisionClient, build_prompt, inspect_image

    load_dotenv(ROOT / ".env")
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("fotos", nargs="+")
    parser.add_argument("--cotizacion", type=float, required=True, help="cotización en línea de Kavak, en pesos")
    parser.add_argument("--version", default="v1")
    parser.add_argument("--model", default=os.environ.get("INSPECTOR_MODEL", "gpt-4.1-mini"))
    parser.add_argument("--max-tokens", type=int, default=int(os.environ.get("INSPECTOR_MAX_TOKENS", "1500")))
    parser.add_argument("--voz", action="store_true", help="lee el resumen en voz")
    parser.add_argument("--play", action="store_true")
    parser.add_argument("--out", default=str(HERE / "escaneo.mp3"))
    args = parser.parse_args()

    paths = {Path(f).name: Path(f) for f in args.fotos}
    missing = [str(f) for f in paths.values() if not f.is_file()]
    if missing:
        sys.exit(f"no encuentro: {', '.join(missing)}")
    client = StrandsVisionClient(build_prompt(ROOT / "versions" / args.version, None), paths.__getitem__,
                                 args.model, args.max_tokens)
    view = dev_view(load_prices(ROOT / "data" / "precios.csv"))
    results = []
    for name in paths:
        print(f"revisando {name}...", file=sys.stderr)
        results.append(inspect_image(name, client, view))
    car = consolidate(results)
    Path(args.out).with_suffix(".json").write_text(car.model_dump_json(indent=2) + "\n", encoding="utf-8")
    text = summary_text(args.cotizacion, car, photos=len(results))
    print(dictamen_text(car))
    print(text)
    if args.voz:
        speak(text, args.out, args.play)


if __name__ == "__main__":
    main()
