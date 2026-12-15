"""Núcleo RSI acústico de AXIA: aprende cuándo confiar en que el ritmo de la 1.ª ventana se repetirá."""
import math
import random

RHYTHM = ("modulation", "periodic")
BASE = {"min_count": 0, "min_regular": 0, "min_hz": 0.0, "max_hz": 34.0}
STEP = {"min_count": 1, "min_regular": 5, "min_hz": 0.5, "max_hz": 0.5}
PROPOSALS, BATCH, UCB_C = 6, 4, 0.5


def keep(policy, f):
    """Conservar como indicio o pedir otra toma. Puede haber modulación sin golpes."""
    return (f["finding"] in RHYTHM and f["hz"] > 0
            and f["count"] >= policy["min_count"]
            and f["regular_pct"] >= policy["min_regular"]
            and policy["min_hz"] <= f["hz"] <= policy["max_hz"])


def score(policy, examples):
    return sum(keep(policy, f) == t for f, t in examples) / len(examples)


def family(f):
    if not keep(BASE, f):
        return "sin_ritmo"
    count = f["count"]
    band = "0" if not count else "1-5" if count < 6 else "6-14" if count < 15 else "15+"
    return f"{f['finding']}/{band}"


def _cuts(policy, f, want):
    """Mover un solo límite para corregir el error observado."""
    if not keep(BASE, f):
        return []
    if want:
        edits = [("min_count", f["count"]), ("min_regular", f["regular_pct"]),
                 ("min_hz", f["hz"]), ("max_hz", f["hz"])]
    else:
        edits = [("min_count", f["count"] + 1), ("min_regular", f["regular_pct"] + 1),
                 ("min_hz", round(f["hz"] + .001, 3)), ("max_hz", round(f["hz"] - .001, 3))]
    return [(k, v) for k, v in edits if keep({**policy, k: v}, f) == want]


def _proposals(policy, errors, rng):
    edits = list(dict.fromkeys(edit for f, t in errors for edit in _cuts(policy, f, t)))
    rng.shuffle(edits)
    candidates = dict.fromkeys(edits, "error")
    for key, initial in BASE.items():
        if policy[key] != initial:
            candidates.setdefault((key, initial), "revert")
    # Mismo presupuesto incluso cuando la muestra no contiene errores.
    steps = [(k, policy[k] + scale * step) for k, step in STEP.items()
             for scale in (-4, -2, -1, 1, 2, 4)]
    rng.shuffle(steps)
    for key, value in steps:
        candidates.setdefault((key, round(value, 3)), "step")
    result = []
    for (key, value), origin in candidates.items():
        p = {**policy, key: value}
        if 0 <= p["min_hz"] <= p["max_hz"] <= 34 and 0 <= p["min_regular"] <= 100 and p["min_count"] >= 0:
            result.append((key, value, origin))
            if len(result) == PROPOSALS:
                return result
    raise RuntimeError("Presupuesto de propuestas incompleto")


def _ucb(stats, arms):
    """UCB1 sobre las familias presentes; familias nuevas primero (orden estable)."""
    for a in arms:
        if a not in stats:
            return a
    total = sum(stats[a]["n"] for a in arms)
    return max(arms, key=lambda a: stats[a]["mean"] + UCB_C * math.sqrt(math.log(total) / stats[a]["n"]))


def train(dev, *, adaptive, seed, rounds):
    """En cada ronda se practica uniformemente o se prioriza una familia según su ganancia previa."""
    if len(dev) < 6 or rounds < 0:
        raise ValueError("se requieren >= 6 ejemplos de desarrollo y rounds >= 0")
    protected = [x for x, y in dev if y and keep(BASE, x)]
    policy, stats, history = dict(BASE), {}, []
    for rnd in range(rounds):
        rng = random.Random(f"axia-rsi/{seed}/{rnd}")  # misma separación práctica/verificación en B y C
        idx = list(range(len(dev)))
        rng.shuffle(idx)
        half = len(dev) // 2
        verify, practice = [dev[i] for i in idx[:half]], [dev[i] for i in idx[half:]]
        fams = {}
        for ex in practice:
            fams.setdefault(family(ex[0]), []).append(ex)
        meta_before = {a: dict(st) for a, st in stats.items()}
        arm = _ucb(stats, sorted(fams)) if adaptive else "uniform"
        batch = rng.choices(fams[arm] if adaptive else practice, k=BATCH)
        errors = [(f, t) for f, t in batch if keep(policy, f) != t]
        cands = _proposals(policy, errors, rng)
        before = score(policy, verify)
        gains, losses = [], []
        for key, value, _ in cands:
            candidate = {**policy, key: value}
            gains.append(score(candidate, verify) - before)
            # Evita ganar por rechazarlo todo si muy pocos ritmos se repiten.
            losses.append(sum(not keep(candidate, x) for x in protected))
        best = max(range(len(cands)), key=lambda i: (not losses[i], gains[i]))
        gain = gains[best]
        k, v, origin = cands[best]
        proposal = {"key": k, "from": policy[k], "to": v, "origin": origin}
        accepted = gain > 0 and losses[best] == 0
        if accepted:
            policy = {**policy, k: v}
        # La familia solo recibe crédito por ediciones derivadas de sus propios errores.
        err_gains = [(-1 if loss else g) for (_, _, o), g, loss in zip(cands, gains, losses)
                     if o == "error"]
        reward = max(err_gains) if err_gains else 0.0
        st = stats.setdefault(arm, {"n": 0, "mean": 0.0})  # B solo lo registra, nunca lo usa
        st["n"] += 1
        st["mean"] = round(st["mean"] + (reward - st["mean"]) / st["n"], 6)
        history.append({
            "round": rnd, "variant": "C" if adaptive else "B",
            "strategy": {"arm": arm, "families": sorted(fams), "batch_errors": len(errors)},
            "proposal": proposal, "gain": round(gain, 6), "accepted": accepted, "reward": round(reward, 6),
            "candidates": [[k, v, o, round(g, 6), loss] for (k, v, o), g, loss in zip(cands, gains, losses)],
            "verify": {"before": round(before, 6), "after": round(before + (gain if accepted else 0), 6)},
            "meta_before": meta_before, "meta_after": {a: dict(x) for a, x in stats.items()},
            "budget": {"practice": BATCH, "proposals": len(cands), "verify_evals": (len(cands) + 1) * len(verify),
                       "guard_evals": len(cands) * len(protected)},
            "policy": dict(policy),
        })
    return policy, history
