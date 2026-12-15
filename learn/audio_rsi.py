"""Núcleo RSI acústico de AXIA: aprende cuándo confiar en que el ritmo de la 1.ª ventana se repetirá."""
import math
import random

RHYTHM = ("modulation", "periodic")
# nombre de la medición, máximo, paso de exploración
LIMITS = {
    "min_count": ("count", 134, 1), "max_count": ("count", 134, 1),
    "min_regular": ("regular_pct", 100, 5), "min_support": ("support", 100, 5),
    "min_balance": ("balance", 100, 5), "min_hz": ("hz", 34., .5), "max_hz": ("hz", 34., .5),
}
BASE = {k: hi if k.startswith("max") else 0 for k, (_, hi, _) in LIMITS.items()}
PROPOSALS, BATCH, UCB_C = 6, 4, 0.5


def keep(policy, f):
    """Conservar como indicio o pedir otra toma. Puede haber modulación sin golpes."""
    return (f["finding"] in RHYTHM and f["hz"] > 0
            and policy["min_count"] <= f["count"] <= policy.get("max_count", 134)
            and (f["finding"] != "modulation" or f.get("support", 0) >= policy.get("min_support", 0))
            and f.get("balance", 0) >= policy.get("min_balance", 0)
            and (f["finding"] != "periodic" or f["regular_pct"] >= policy["min_regular"])
            and policy["min_hz"] <= f["hz"] <= policy["max_hz"])


def score(policy, examples):
    return sum(keep(policy, f) == t for f, t in examples) / len(examples)


def family(f):
    count = f["count"]
    band = "0" if not count else "1-5" if count < 6 else "6-14" if count < 15 else "15+"
    return f"{f['finding']}/{band}"


def _priority(stats, key):
    if key not in stats:
        return math.inf
    total = sum(entry["n"] for entry in stats.values())
    return stats[key]["mean"] + UCB_C * math.sqrt(math.log(total) / stats[key]["n"])


def _ucb(stats, arms):
    return max(arms, key=lambda key: _priority(stats, key))


def _update(stats, key, reward):
    entry = stats.setdefault(key, {"n": 0, "mean": 0.0})
    entry["n"] += 1
    entry["mean"] += (reward - entry["mean"]) / entry["n"]


def _applies(key, f):
    return not ((key == "min_regular" and f["finding"] != "periodic")
                or (key == "min_support" and f["finding"] != "modulation"))


def _allowed(protected):
    """Repeticiones que una política puede perder: 10 % de las protegidas, pues algunas son fortuitas."""
    return len(protected) // 10


def _bounds(protected):
    bounds, skip = {}, _allowed(protected)
    for key, (field, high, _) in LIMITS.items():
        values = [f.get(field, 0) for f in protected if _applies(key, f)]
        lower = key.startswith("min")
        values.sort(reverse=not lower)
        bounds[key] = values[min(skip, len(values) - 1)] if values else high if lower else 0
    return bounds


def _proposals(policy, errors, rng, ranking, bounds):
    # Las repeticiones se protegen en todo desarrollo, con tolerancia. Solo se corrigen falsas aceptaciones.
    edits = {}
    for f in errors:
        for key, (field, _, _) in LIMITS.items():
            if not _applies(key, f):
                continue
            unit = .5 if field == "hz" else 1
            scaled = f.get(field, 0) / unit
            value = unit * (math.floor(scaled) + 1 if key.startswith("min") else math.ceil(scaled) - 1)
            edits[key, round(value, 3)] = "error"
    for key, initial in BASE.items():
        if policy[key] != initial:
            edits.setdefault((key, initial), "revert")
    for key, (_, _, step) in LIMITS.items():
        for scale in (-4, -2, -1, 1, 2, 4):
            edits.setdefault((key, round(policy[key] + scale * step, 3)), "step")
    valid = []
    for (key, value), origin in edits.items():
        if not 0 <= value <= LIMITS[key][1] or value == policy[key]:
            continue
        p = {**policy, key: value}
        if p["min_hz"] <= p["max_hz"] and p["min_count"] <= p["max_count"]:
            valid.append((key, value, origin))
    rng.shuffle(valid)

    def order(edit):
        key, value, origin = edit
        blocked = value > bounds[key] if key.startswith("min") else value < bounds[key]
        priority = _priority(ranking, key) if ranking is not None else 0
        return blocked, ("error", "revert", "step").index(origin), -priority

    valid.sort(key=order)
    return valid[:PROPOSALS]


def train(dev, *, adaptive, seed, rounds, rank_keys=None):
    """En cada ronda se practica uniformemente o se prioriza una familia según su ganancia previa."""
    if len(dev) < 6 or rounds < 0:
        raise ValueError("se requieren >= 6 ejemplos de desarrollo y rounds >= 0")
    rank_keys = adaptive if rank_keys is None else rank_keys
    key_stats = {}
    protected = [x for x, y in dev if y and keep(BASE, x)]
    bounds, allowed = _bounds(protected), _allowed(protected)
    policy, stats, history = dict(BASE), {}, []
    for rnd in range(rounds):
        rng = random.Random(f"axia-rsi/{seed}/{rnd}")  # misma separación práctica/verificación en B y C
        idx = list(range(len(dev)))
        rng.shuffle(idx)
        half = len(dev) // 2
        verify, practice = [dev[i] for i in idx[:half]], [dev[i] for i in idx[half:]]
        pool = [f for f, target in practice if not target and keep(policy, f)]
        fams = {}
        for f in pool:
            fams.setdefault(family(f), []).append(f)
        meta_before = {a: dict(st) for a, st in stats.items()}
        arm, population = "uniform", pool
        if adaptive:
            arm = _ucb(stats, sorted(fams)) if fams else "explore"
            population = fams.get(arm, [])
        errors = rng.choices(population, k=BATCH) if population else []
        cands = _proposals(policy, errors, rng, key_stats if rank_keys else None, bounds)
        before = score(policy, verify)
        gains, losses = [], []
        for key, value, _ in cands:
            candidate = {**policy, key: value}
            gains.append(score(candidate, verify) - before)
            # Evita ganar por rechazarlo todo si muy pocos ritmos se repiten.
            losses.append(sum(not keep(candidate, x) for x in protected))
        best = max(range(len(cands)), key=lambda i: (losses[i] <= allowed, gains[i]))
        gain = gains[best]
        k, v, origin = cands[best]
        proposal = {"key": k, "from": policy[k], "to": v, "origin": origin}
        accepted = gain > 0 and losses[best] <= allowed
        if accepted:
            policy = {**policy, k: v}
        # La familia solo recibe crédito por ediciones derivadas de sus propios errores.
        err_gains = [(-1 if loss > allowed else g) for (_, _, o), g, loss in zip(cands, gains, losses)
                     if o == "error"]
        reward = max(err_gains) if err_gains else 0.0
        if errors:
            _update(stats, arm, reward)
        for (key, _, _), g, loss in zip(cands, gains, losses):
            _update(key_stats, key, -1 if loss > allowed else g)
        history.append({
            "round": rnd, "key_stats": {k: dict(v) for k, v in key_stats.items()},
            "strategy": {"arm": arm, "rank_keys": rank_keys, "families": sorted(fams), "batch_errors": len(errors)},
            "proposal": proposal, "gain": round(gain, 6), "accepted": accepted, "reward": round(reward, 6),
            "candidates": [[k, v, o, round(g, 6), loss] for (k, v, o), g, loss in zip(cands, gains, losses)],
            "verify": {"before": round(before, 6), "after": round(before + (gain if accepted else 0), 6)},
            "meta_before": meta_before, "meta_after": {a: dict(x) for a, x in stats.items()},
            "budget": {"practice": len(errors), "proposals": len(cands), "verify_evals": (len(cands) + 1) * len(verify),
                       "guard_evals": len(cands) * len(protected)},
            "policy": dict(policy),
        })
    return policy, history
