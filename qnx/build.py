import base64
import sys
from pathlib import Path

name = sys.argv[1]
if name == 'casos':
    page = Path('casos.html').read_text().replace('EXAMPLES_JSON', Path('examples.json').read_text())
    page = page.replace('/*inspection*/', Path('inspection.js').read_text())
    page = page.replace('/*view*/', Path('scene/view.js').read_text())
elif name == 'iphone':
    page = Path('iphone/index.html').read_text()
    for script in ('capture.js', 'app.js'):
        page = page.replace('/*' + script + '*/', (Path('iphone') / script).read_text())
else:
    page = Path('index.html').read_text()
if name in ('iphone', 'casos'):
    page = page.replace('/*tone.js*/', Path('iphone/tone.js').read_text())
    page = page.replace('/*measure*/', Path('measure.js').read_text())
page = page.replace('/*classifier*/', Path('classifier.js').read_text())
page = page.replace('MODEL_JSON', Path('model.json').read_text())
page = page.replace('WASM_BASE64', base64.b64encode(Path('dist/audio.wasm').read_bytes()).decode())
Path(f'dist/{name}.html').write_text(page)
