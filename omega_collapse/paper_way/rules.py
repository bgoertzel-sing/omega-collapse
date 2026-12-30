"""Labels for question A (docs/PAPER_WAY_PLAN.md). Distance AND variety are both needed for "seen"."""
from __future__ import annotations

from typing import Dict, Sequence

import numpy as np

LEVEL_MAX, MOVING_MIN = 0.10, 0.20
FALL_MAX, FALL_CLEAR = 0.80, 0.90
LOW_MAX, LOW_CLEAR = 0.50, 0.60
MIN_RUNS, SHARE = 3, 2 / 3
SEEN, NOT, UNCLEAR = "seen", "not seen", "can't tell"


def late_rise(d: Sequence[float]) -> float:
    """Fitted rise of the distance to interval 1 over the last half of the run, as a share of its mean there."""
    d = np.asarray(d, dtype=float)
    if len(d) < 8 or not np.isfinite(d).all():
        raise ValueError("need at least 8 finite intervals")
    y = d[len(d) // 2:]
    if y.mean() <= 0:
        raise ValueError("no distance from interval 1")
    return float(np.polyfit(np.arange(len(y)), y, 1)[0] * (len(y) - 1) / y.mean())


def label_run(d: Sequence[float], s_eff: Sequence[float], ref_s_eff: float) -> Dict[str, object]:
    """d: distance to interval 1 (interval 1 included); s_eff: Vendi effective number per interval."""
    if len(d) != len(s_eff):
        raise ValueError("distance and variety cover different intervals")
    v = np.asarray(s_eff, dtype=float) - 1.0
    if not np.isfinite(v).all() or v[:4].mean() <= 0 or ref_s_eff <= 1:
        raise ValueError("bad variety values")
    rise = late_rise(d)
    late = v[-(len(v) // 4):].mean()
    fall, low = float(late / v[:4].mean()), float(late / (ref_s_eff - 1.0))
    dist = "levels off" if rise <= LEVEL_MAX else "still moving" if rise >= MOVING_MIN else "unclear"
    if fall <= FALL_MAX or low <= LOW_MAX:
        var = "low or falling"
    elif fall >= FALL_CLEAR and low >= LOW_CLEAR:
        var = "fine"
    else:
        var = "unclear"
    lab = SEEN if (dist, var) == ("levels off", "low or falling") else \
        NOT if dist == "still moving" or var == "fine" else UNCLEAR
    return {"late_rise": rise, "fall": fall, "low": low, "distance": dist, "variety": var, "label": lab}


def both_views(a: str, b: str) -> str:
    return a if a == b else UNCLEAR


def label_arm(labels: Sequence[str]) -> str:
    n = len(labels)
    if n < MIN_RUNS:
        return UNCLEAR
    s, x = labels.count(SEEN), labels.count(NOT)
    if s >= SHARE * n and x == 0:
        return SEEN
    if x >= SHARE * n and s == 0:
        return NOT
    return UNCLEAR


# ───────────────────────── question B: does an arm differ on the whole pattern? ─────────────────────────
CONFIDENCE = 1 - 0.05 / 4       # four contrasts: R - B, R - P, D2g - B, D2g - P
MARGIN = 0.10
DIFFERS_LESS, DIFFERS_MORE, SAME = "differs (less collapse)", "differs (more collapse)", "no difference"


def t_quantile(df: float, confidence: float) -> float:
    """Two-sided t limit, by bisection on the p value."""
    from ..metrics.stats import t_two_sided_p
    lo, hi = 0.0, 1e4
    for _ in range(100):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if t_two_sided_p(mid, df) > 1 - confidence else (lo, mid)
    return hi


def welch(a: Sequence[float], b: Sequence[float], confidence: float = CONFIDENCE) -> Dict[str, float]:
    """Mean of a minus mean of b with its Welch t interval; one value per run."""
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    if min(len(a), len(b)) < MIN_RUNS or not (np.isfinite(a).all() and np.isfinite(b).all()):
        raise ValueError("need at least 3 finite runs per arm")
    va, vb = a.var(ddof=1) / len(a), b.var(ddof=1) / len(b)
    gap, se = float(a.mean() - b.mean()), float(np.sqrt(va + vb))
    if se == 0:
        return {"gap": gap, "low": gap, "high": gap}
    df = (va + vb) ** 2 / (va ** 2 / (len(a) - 1) + vb ** 2 / (len(b) - 1))
    t = t_quantile(df, confidence)
    return {"gap": gap, "low": gap - t * se, "high": gap + t * se}


def label_contrast(rise: Dict[str, float], variety: Dict[str, float]) -> str:
    """rise: gap in late_rise; variety: gap in `low`. Higher means less collapse for both."""
    if rise["low"] > 0 and variety["low"] > 0:
        return DIFFERS_LESS
    if rise["high"] < 0 and variety["high"] < 0:
        return DIFFERS_MORE
    if all(-MARGIN < g["low"] and g["high"] < MARGIN for g in (rise, variety)):
        return SAME
    return UNCLEAR


def label_mechanism(vs_b: str, vs_p: str) -> str:
    """One arm of ours against both B and P; each label already agrees between the two views."""
    return both_views(vs_b, vs_p)
