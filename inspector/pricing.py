"""Precio por hallazgo: la fila dev de la tabla si existe; si no, el precio que propuso el modelo."""
from data.prices import lookup


def apply_prices(result, view):
    findings = []
    for f in result.findings:
        cost = lookup(view, f.part, f.damage)
        if cost is None:
            findings.append(f.model_copy(update={"price_source": "propuesto"}))
        else:
            findings.append(f.model_copy(update={"price_mxn": cost, "price_source": "tabla"}))
    return result.model_copy(update={"findings": findings, "discount_mxn": sum(f.price_mxn for f in findings)})
