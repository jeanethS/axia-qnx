"""Decode local copies of the fixed benchmark, without touching the source files."""
import json
from pathlib import Path
import re
import subprocess
import sys
import zipfile

root = Path(sys.argv[1])
manifest = Path(__file__).with_name('manifest.json').read_text()
(root / 'pcm').mkdir(exist_ok=True)
with zipfile.ZipFile(sys.argv[2]) as archive:
    for row in json.loads(manifest):
        key = row['id']
        if not re.fullmatch('[A-Za-z0-9_-]{11,16}', key):
            raise ValueError('ID inválido')
        data = None
        if 'filename' in row:
            data = archive.read(row['filename'])
            args = ['-i', 'pipe:0']
        else:
            args = ['-i', str(root / 'media' / key)]
            if row['source'] != 'AXIA':
                args += ['-af', 'asetpts=N/SR/TB,aresample=16000,atrim=end_sample=64000']
            args += ['-t', '4']
        pcm = subprocess.check_output(['ffmpeg', '-v', 'error', '-xerror', *args,
                                       '-ac', '1', '-ar', '16000', '-f', 's16le', '-'], input=data)
        (root / 'pcm' / key).write_bytes(pcm)
(root / 'manifest.json').write_text(manifest)
