"""Comportamiento del frontend AXIA que se puede comprobar sin navegador."""
from pathlib import Path

APP_JS = (Path(__file__).resolve().parents[1] / "public" / "app.js").read_text(encoding="utf-8")


def test_views_follow_the_address_so_back_button_works():
    # Sin esto, Atrás saca al usuario del sitio y un enlace a #evaluar no cambia de pantalla.
    assert "addEventListener('popstate'" in APP_JS
    assert "history.pushState" in APP_JS
