"""Package the six four-second excerpts outside the source tree."""
import base64
import json
from pathlib import Path
import subprocess
import sys
import wave
from english import build

samples = Path(sys.argv[1])
data = json.loads(Path('examples.json').read_text())
measured = json.loads(subprocess.check_output(['node', 'examples.cjs', samples]))
if data != measured:
    raise ValueError('Las tomas no coinciden con las mediciones publicadas.')


def excerpt(row):
    with wave.open(str(samples / (row['name'] + '.wav'))) as src:
        if src.getparams()[:3] != (1, 2, 16000):
            raise ValueError('Se requiere PCM mono de 16 bits a 16 kHz.')
        src.setpos(row['start'] * 16000)
        pcm = src.readframes(64000)
    if len(pcm) != 128000:
        raise ValueError('Faltan muestras')
    return base64.b64encode(pcm).decode('ascii')


clips = [[excerpt(row) for row in pair] for pair in data]
car = subprocess.check_output(['node', 'scene/build.cjs'], text=True)
html = Path('scene/panel.html').read_text()
for marker, file in {
    '/*style*/': 'scene/panel.css',
    '/*classifier*/': 'classifier.js',
    '/*tone.js*/': 'iphone/tone.js',
    '/*measure*/': 'measure.js',
    '/*blind*/': 'blind.js',
    'BANK_JSON': 'scene/bank.json',
    '/*app*/': 'scene/panel.js',
}.items():
    html = html.replace(marker, Path(file).read_text())
html = html.replace('WASM_BASE64', base64.b64encode(Path('dist/audio.wasm').read_bytes()).decode())
html = html.replace('/*car*/', car).replace('const clips=null;', 'const clips=' + json.dumps(clips) + ';')
out = Path('dist/demo')
out.mkdir(exist_ok=True)
(out / 'casos.html').write_text(html)
(out / 'index.html').write_text(html)
for name in ('audio.html','iphone.html'):
    (out / name).write_bytes((Path('dist') / name).read_bytes())
(out / 'vercel.json').write_bytes(Path('vercel.json').read_bytes())
build(out)
