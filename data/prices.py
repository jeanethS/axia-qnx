"""Tabla de precios de reparación (data/precios.csv) con split fijo por fila.

70 % de las filas son dev: el inspector las ve como tabla. 30 % son test: quedan escondidas y el inspector tiene
que proponer precio; eval/score.py mide el error en MXN contra ellas. El split es por sha256("pieza|daño").
Los costos son estimaciones del equipo (sintéticos): miden consistencia con la tabla, no precisión comercial.
"""
import csv
import hashlib

DEV_PERCENT = 70


def _bucket(row):
    key = f"{row['pieza']}|{row['daño']}"
    return int(hashlib.sha256(key.encode("utf-8")).hexdigest()[:8], 16) % 100


def load_prices(path):
    with open(path, encoding="utf-8", newline="") as fh:
        return [{**row, "costo_mxn": int(row["costo_mxn"])} for row in csv.DictReader(fh)]


def dev_rows(rows):
    return [r for r in rows if _bucket(r) < DEV_PERCENT]


def test_rows(rows):
    return [r for r in rows if _bucket(r) >= DEV_PERCENT]


def dev_view(rows):
    """Lo único que puede ver el inspector."""
    return dev_rows(rows)


def lookup(view, part, damage):
    for r in view:
        if r["pieza"] == part and r["daño"] == damage:
            return r["costo_mxn"]
    return None
