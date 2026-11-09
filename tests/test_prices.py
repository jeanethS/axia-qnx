import hashlib
import importlib.util
from pathlib import Path

from core.taxonomy import DAMAGES, PARTS

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("data_prices", ROOT / "data" / "prices.py")
prices = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(prices)

CSV = ROOT / "data" / "precios.csv"


def test_splits_rows_70_30_deterministically():
    rows = prices.load_prices(CSV)
    dev, test = prices.dev_rows(rows), prices.test_rows(rows)

    assert 50 <= len(rows) <= 70
    assert len(dev) + len(test) == len(rows)
    assert 0.55 < len(dev) / len(rows) < 0.85
    for r in rows:
        key = f"{r['pieza']}|{r['daño']}"
        expected_dev = int(hashlib.sha256(key.encode("utf-8")).hexdigest()[:8], 16) % 100 < 70
        assert (r in dev) == expected_dev
    assert prices.dev_rows(list(reversed(rows))) == list(reversed(dev))


def test_dev_view_hides_test_rows():
    rows = prices.load_prices(CSV)
    view = prices.dev_view(rows)
    hidden = {(r["pieza"], r["daño"]) for r in prices.test_rows(rows)}

    assert hidden
    assert not hidden & {(r["pieza"], r["daño"]) for r in view}
    assert prices.lookup(view, *next(iter(hidden))) is None
    first_dev = prices.dev_rows(rows)[0]
    assert prices.lookup(view, first_dev["pieza"], first_dev["daño"]) == first_dev["costo_mxn"]


def test_every_row_uses_taxonomy():
    rows = prices.load_prices(CSV)
    seen = set()
    for r in rows:
        assert r["pieza"] in PARTS
        assert r["daño"] in DAMAGES
        assert isinstance(r["costo_mxn"], int) and r["costo_mxn"] > 0
        assert r["fuente"]
        assert (r["pieza"], r["daño"]) not in seen
        seen.add((r["pieza"], r["daño"]))
