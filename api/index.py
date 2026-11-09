"""Entrada de Vercel: la app de inspector/ui.py (página, /api/state y /api/inspect), sin estado local."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from inspector import ui  # noqa: E402

# En Vercel solo /tmp se puede escribir.
ui.run_log_path = lambda root=None: Path("/tmp/inspections.jsonl")


class handler(ui.Handler):
    def do_GET(self):
        self.path = self.path.split("?")[0]
        super().do_GET()

    def do_POST(self):
        self.path = self.path.split("?")[0]
        # ui.Handler compara el origen contra http://; aquí el mismo origen llega por https.
        if self.headers.get("Origin") == "https://" + self.headers.get("Host", ""):
            del self.headers["Origin"]
        super().do_POST()
