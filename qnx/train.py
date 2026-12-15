"""Train from the original Car Diagnostics ZIP without extracting the audio."""
from collections import Counter
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import wave
import zipfile

import numpy as np
from scipy.signal import resample_poly
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import balanced_accuracy_score
from sklearn.preprocessing import StandardScaler

HERE = Path(__file__).parent
LABELS = {
    'bad_ignition': ('startup', 'problema de encendido'),
    'dead_battery': ('startup', 'batería descargada'),
    'low_oil': ('idle', 'nivel bajo de aceite'),
    'normal_brakes': ('braking', 'frenado de referencia'),
    'normal_engine_idle': ('idle', 'ralentí de referencia'),
    'normal_engine_startup': ('startup', 'arranque de referencia'),
    'power_steering': ('idle', 'dirección asistida'),
    'serpentine_belt': ('idle', 'banda de accesorios'),
    'worn_out_brakes': ('braking', 'desgaste de frenos'),
}


def read_clip(archive, item):
    if item.file_size > 1_000_000:
        raise ValueError(item.filename)
    with wave.open(io.BytesIO(archive.read(item))) as wav:
        hz = wav.getframerate()
        if (wav.getnchannels(), wav.getsampwidth()) != (1, 2) or hz not in (24000, 44100, 48000):
            raise ValueError(item.filename)
        raw = wav.readframes(3 * hz // 2)
    key = hashlib.sha256(raw).digest()
    if len(raw) != 3 * hz:
        raise ValueError(f'Short clip: {item.filename}')
    return key, resample_poly(np.frombuffer(raw, '<i2') / 32768, 16000, hz).astype('float32')


def dataset(path):
    rng = np.random.default_rng(42)
    rows = []
    with zipfile.ZipFile(path) as archive:
        for label in LABELS:
            files = [i for i in archive.infolist() if i.filename.endswith('.wav')
                     and Path(i.filename).parent.name == label and 'combined' not in Path(i.filename).parts]
            files.sort(key=lambda i: int(Path(i.filename).stem.split('_')[-1]))
            # Adjacent IDs are a proxy only. The archive lacks source IDs.
            folds = rng.permutation((len(files) + 4) // 5) % 5
            rows.extend((label, folds[i // 5], *read_clip(archive, item))
                        for i, item in enumerate(files))
    if len(rows) != 949:
        raise ValueError('Expected 949 single-label files')
    counts = Counter(r[2] for r in rows)
    single = [r for r in rows if counts[r[2]] == 1]
    print('Dropped repeated windows:', len(rows)-len(single))
    labels, folds, _, pcm = zip(*single)
    script = """
    const {features}=require('./classifier.js');
    const data=new Float32Array(Uint8Array.from(require('fs').readFileSync(0)).buffer);
    for(let i=0;i<data.length;i+=24000) console.log(JSON.stringify(features(data.subarray(i,i+24000))));
    """
    lines = subprocess.check_output(['node', '-e', script], cwd=HERE, input=b''.join(pcm)).splitlines()
    good = np.array([line != b'null' for line in lines])
    print('Rejected quality:', (~good).sum())
    return np.array([json.loads(line) for line in lines if line != b'null']), np.array(labels)[good], np.array(folds)[good]


def train(path):
    x, y, fold = dataset(path)
    fit, dev, test = fold >= 2, fold == 1, fold == 0
    print('Fit, validation, test:', fit.sum(), dev.sum(), test.sum())
    scaler = StandardScaler().fit(x[fit])
    z = scaler.transform(x)
    models = [
        LinearDiscriminantAnalysis(solver='lsqr', shrinkage='auto', priors=np.full(9, 1/9)),
        LogisticRegression(class_weight='balanced', max_iter=1000, alpha=5),
    ]
    scores = []
    for candidate in models:
        candidate.fit(z[fit], y[fit])
        scores.append(balanced_accuracy_score(y[dev], candidate.predict(z[dev])))
        print(type(candidate).__name__, 'validation macro recall', scores[-1])
    winner = models[np.argmax(scores)]
    classes = []
    for label, w, b in zip(winner.classes_, winner.coef_, winner.intercept_):
        group = z[fit & (y == label)]
        center = group.mean(axis=0)
        radius = np.quantile(((group-center)**2).sum(axis=1), .95)
        phase, name = LABELS[label]
        classes.append(dict(label=label, phase=phase, name=name, w=w.tolist(), b=float(b),
                            center=center.tolist(), radius2=float(radius)))
    model = dict(mean=scaler.mean_.tolist(), scale=scaler.scale_.tolist(), classes=classes)
    script = """
    const {rankWindow}=require('./classifier.js');
    const [model,rows]=JSON.parse(require('fs').readFileSync(0,'utf8'));
    for(const x of rows){
      const {row,accepted}=rankWindow(model,x);
      console.log(row.label, Number(accepted));
    }
    """
    lines = subprocess.check_output(['node', '-e', script], cwd=HERE, text=True,
                                    input=json.dumps([model, x[test].tolist()])).splitlines()
    pred, accepted = np.array([line.split() for line in lines]).T
    assert np.array_equal(pred, winner.predict(z[test]))
    valid = accepted == '1'
    correct = pred == y[test]
    shown = valid & np.array([LABELS[a][0] == LABELS[b][0] for a, b in zip(pred, y[test])])
    print('With known phase: shown, correct', shown.sum(), (shown & correct).sum())
    print('Test macro recall', balanced_accuracy_score(y[test], pred))
    print('Class / count / correct / accepted / accepted correct')
    for label in [*LABELS, 'total']:
        mask = (y[test] == label) if label != 'total' else np.ones(len(pred), bool)
        print(label, mask.sum(), (mask & correct).sum(), (mask & valid).sum(), (mask & valid & correct).sum())
    (HERE / 'model.json').write_text(json.dumps(model, ensure_ascii=False, allow_nan=False) + '\n')


if __name__ == '__main__':
    train(sys.argv[1])
