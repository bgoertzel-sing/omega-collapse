"""Decision rules of docs/DIRECT_TEST_PLAN.md sections 2-5, as functions of per-run numbers. Reads no files."""
import math

import numpy as np

from omega_collapse.metrics.stats import t_two_sided_p

MARGIN, ALPHA = 0.03, 0.05
MAX_JUMPS, CONTINUITY_TOLERANCE = 0.08, 0.05
EPS = 1e-12                             # so that a difference of exactly 0.03 is not lost to rounding

PASS = "PASS"
JUMPING = "diverse, but by jumping; not a pass"
NOT_SHOWN = "not shown: too much spread for this many runs"
SMALL = "a difference, smaller than the margin; not a pass"
NO_ANSWER = "no answer"
NO_SIGN = "no sign that it helps; not a pass"
NOT_ALL_TEXT = "not seen in all text"
TEXT_AMOUNT = "difference may come from the amount of text"
REPLY_LENGTH = "may partly come from reply length"


def _p_above(diff, se, df):
    """One-sided p for diff > 0."""
    if se == 0:
        return 0.0 if diff > 0 else 1.0
    t = diff / se
    p = t_two_sided_p(abs(t), df) / 2
    return p if t > 0 else 1 - p


def compare(x, y):
    """mean(x) - mean(y) over runs, pooled one-sided t tests against 0 and against the margin."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    nx, ny = len(x), len(y)
    if min(nx, ny) < 2 or not (np.isfinite(x).all() and np.isfinite(y).all()):
        raise ValueError("each arm needs at least two runs with finite scores")
    df = nx + ny - 2
    var = (x.var(ddof=1) * (nx - 1) + y.var(ddof=1) * (ny - 1)) / df
    se = math.sqrt(var * (1 / nx + 1 / ny))
    d = float(x.mean() - y.mean())
    p0, pm = _p_above(d, se, df), _p_above(d - MARGIN, se, df)
    return {"difference": d, "n": [nx, ny], "p_above_0": p0, "above_0": p0 < ALPHA,
            "p_above_margin": pm, "above_margin": pm < ALPHA}


def guards(arm_jumps, arm_continuity, b_continuity):
    j = arm_jumps <= MAX_JUMPS + EPS
    c = arm_continuity >= b_continuity - CONTINUITY_TOLERANCE - EPS
    return {"jumps_ok": bool(j), "continuity_ok": bool(c), "ok": bool(j and c)}


def conclusion(c, guards_ok):
    """The table of section 3, row by row."""
    d = c["difference"]
    if d >= MARGIN - EPS:
        if not c["above_0"]:
            return NOT_SHOWN
        return PASS if guards_ok else JUMPING
    if d > 0:
        return SMALL if c["above_0"] else NO_ANSWER
    return NO_SIGN


def with_views(equal, full, guards_ok):
    """The equal-utterance view decides; the full view only adds a note."""
    out = {"conclusion": conclusion(equal, guards_ok), "note": None}
    full_passes = conclusion(full, guards_ok) == PASS
    if out["conclusion"] == PASS and not full_passes:
        out["note"] = NOT_ALL_TEXT
    elif out["conclusion"] != PASS and full_passes:
        out["note"] = TEXT_AMOUNT
    return out


def declines(early_minus_late):
    """Section 4: one-sided one-sample t test over the B runs."""
    v = np.asarray(early_minus_late, float)
    if len(v) < 2 or not np.isfinite(v).all():
        raise ValueError("needs at least two B runs with finite values")
    p = _p_above(float(v.mean()), float(v.std(ddof=1)) / math.sqrt(len(v)), len(v) - 1)
    return {"mean_decline": float(v.mean()), "p": p, "declines": p < ALPHA}


def q1_headline(conc, b_declines, trimmed_difference):
    if conc != PASS:
        return f"Q1: {conc}."
    s = ("Q1: PASS. R stayed more diverse than B, the same agents without our mechanism, which did lose diversity"
         if b_declines else "Q1: PASS. R was more diverse than B")
    if trimmed_difference < MARGIN - EPS:
        s += f"; the difference {REPLY_LENGTH}"
    return s + "."


def q2_headline(conc, d2g_minus_r):
    """d2g_minus_r: compare(D2g, R) in the deciding view, and compare(R, D2g) for the reverse claim."""
    fwd, rev = d2g_minus_r
    if conc == PASS:
        return "Q2: PASS. D2g more diverse than R."
    s = f"Q2: {conc}. Goals not shown to add anything"
    if rev["difference"] >= MARGIN - EPS and rev["above_0"]:
        s += "; random clearly better"
    return s + "."


def stopped():
    return {"Q1": "Q1: not a pass: too much jumping.", "Q2": "Q2: no answer."}
