import base64
from pathlib import Path

page = Path('index.html').read_text()
page = page.replace('/*classifier*/', Path('classifier.js').read_text())
page = page.replace('MODEL_JSON', Path('model.json').read_text())
page = page.replace('WASM_BASE64', base64.b64encode(Path('dist/audio.wasm').read_bytes()).decode())
Path('dist/audio.html').write_text(page)
