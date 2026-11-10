import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from eval import score
rows = [json.loads(l) for f in sys.argv[1:] for l in open(f) if l.strip()]
for v in dict.fromkeys(r["version"] for r in rows):
    rs = [r for r in rows if r["version"] == v]
    pairs = [(set(r["predicted"]), set(r["expected"])) for r in rs]
    m, per = score.macro_f1(pairs)
    succ = sum(score.image_f1(p, g) >= 0.6 for p, g in pairs) / len(pairs)
    print(f"{v}: macro-F1 {m:.3f} | success {succ:.0%} | JSON ok {sum(r['json_ok'] for r in rs)}/{len(rs)} | n={len(rs)}")
