import importlib.util
from pathlib import Path

from core.schemas import InspectionResult

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("demo_escaneo", ROOT / "demo" / "escaneo.py")
escaneo = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(escaneo)


def photo(name, *findings):
    items = [{"part": p, "damage": d, "confidence": c, "price_mxn": price, "price_source": source}
             for p, d, c, price, source in findings]
    return InspectionResult.model_validate({"image_id": name, "findings": items, "discount_mxn": sum(f[3] for f in findings)})


FRONT = photo("frente.jpg", ("Hood", "Dent", 0.7, 3500, "tabla"), ("Headlight", "Scratch", 0.6, 250, "propuesto"))
SIDE = photo("lado.jpg", ("Hood", "Dent", 0.9, 3500, "tabla"), ("Front-door", "Scratch", 0.8, 2000, "tabla"))


def test_same_damage_seen_in_two_photos_counts_once():
    car = escaneo.consolidate([FRONT, SIDE])
    assert [(f.part, f.damage) for f in car.findings] == [("Hood", "Dent"), ("Headlight", "Scratch"), ("Front-door", "Scratch")]
    assert car.findings[0].confidence == 0.9
    assert car.discount_mxn == 5750


def test_range_separates_table_prices_from_model_guesses():
    car = escaneo.consolidate([FRONT, SIDE])
    assert escaneo.estimate(250000, car) == (244250, 244500)


def test_estimate_never_goes_below_zero():
    assert escaneo.estimate(1000, escaneo.consolidate([FRONT, SIDE])) == (0, 0)


def test_summary_says_it_is_not_an_offer():
    text = escaneo.summary_text(250000, escaneo.consolidate([FRONT, SIDE]), photos=2)
    assert text == ("Tu cotización es de 250000 pesos. En 2 fotos vi 3 daños. "
                    "Por esos daños, espera entre 244250 y 244500 pesos. "
                    "Es un estimado: el precio lo fija la inspección.")


def test_summary_without_damage():
    clean = escaneo.consolidate([photo("frente.jpg")])
    assert escaneo.summary_text(250000, clean, photos=1) == (
        "Tu cotización es de 250000 pesos. En 1 foto no vi daños. Es un estimado: el precio lo fija la inspección.")
