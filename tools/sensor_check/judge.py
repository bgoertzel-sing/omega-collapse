"""F1 marks, tuning rule and verdict (docs/SENSOR_CHECK_PLAN.md, sections 2 to 4). Exploratory; authorizes nothing.

A row is one main turn: {"run", "agent", "round", "kind", "allowed", "need", "before", "after", "twin_before", "twin_after"}.
The twin is the same sensor on the same memory with the words swapped at random (sensors.twin_tokens): what it shows
comes from time, message length, STI or speakers, not from what was said. "allowed" lists the kinds arm R could draw in
that turn: other moves are compared only on turns where the intended move was allowed too, because a move that is only
allowed when its need is high would otherwise seem to lower it. The run is the unit throughout.
run.py applies it to stored reads.
"""
from __future__ import annotations

import math

NEEDS = ("novelty", "relatedness", "uptake", "closure")
OWN = {"novelty": "DevelopNeglected", "relatedness": "ConnectClusters", "uptake": "Predict", "closure": "ReviveStale"}
# Left out of the comparison (reported only): FarRecall brings back old content; Objection opens an item.
LEFT_OUT = {"novelty": {"FarRecall"}, "closure": {"Objection"}}
RUNS = 18              # judging runs, exactly
MAX_ENDS = 0.10        # share of reads at exactly 0 or 1
MIN_LEVELS = 20        # distinct levels per run, rounded to 0.01
MIN_CHANGED = 0.50     # share of turns whose level changes by at least CHANGE
CHANGE = 0.01
RUN_SHARE = 5 / 6      # share of runs that must meet each spread mark
SIZE = 0.05            # smallest mean effect that matters, on the 0-1 scale
ALPHA = 0.01           # one-sided, per test
MIN_MOVES = 5          # own moves and comparison moves needed in every run


def t_cdf(x, df, n=2000):
    c = math.exp(math.lgamma((df + 1) / 2) - math.lgamma(df / 2)) / math.sqrt(df * math.pi)
    h = abs(x) / n
    f = [(1 + (i * h) ** 2 / df) ** (-(df + 1) / 2) for i in range(n + 1)]
    a = c * h / 3 * (f[0] + f[-1] + 4 * sum(f[1:-1:2]) + 2 * sum(f[2:-1:2]))
    return 0.5 + math.copysign(a, x)


def t_crit(df, alpha=ALPHA):
    lo, hi = 0.0, 50.0
    for _ in range(50):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if t_cdf(mid, df) < 1 - alpha else (lo, mid)
    return hi


def mean(v):
    return sum(v) / len(v)


def tstat(v):
    m = mean(v)
    sd = math.sqrt(sum((x - m) ** 2 for x in v) / (len(v) - 1))
    return m / (sd / math.sqrt(len(v))) if sd > 0 else (0.0 if m == 0 else math.copysign(1e9, m))


def by_run(rows):
    out = {}
    for r in rows:
        out.setdefault(r["run"], []).append(r)
    return out


def spread(rows):
    per = {}
    for run, R in by_run(rows).items():
        lv = [r[k] for r in R for k in ("before", "after")]
        per[run] = {"ends": mean([x in (0.0, 1.0) for x in lv]), "levels": len({round(x, 2) for x in lv}),
                    "changed": mean([abs(r["after"] - r["before"]) >= CHANGE for r in R])}
    ok = {"ends": mean([p["ends"] <= MAX_ENDS for p in per.values()]),
          "levels": mean([p["levels"] >= MIN_LEVELS for p in per.values()]),
          "changed": mean([p["changed"] >= MIN_CHANGED for p in per.values()])}
    return {"pass": all(v >= RUN_SHARE - 1e-9 for v in ok.values()), "share_of_runs_ok": ok, "per_run": per}


def effects(rows, need):
    """Per run: own = mean change after the intended move; gap = own minus the comparison moves; net = gap minus the
    twin's gap. None if a run has too few moves."""
    out = {"own": [], "gap": [], "net": []}
    for run, R in sorted(by_run(rows).items()):
        a = [r for r in R if r["kind"] == OWN[need]]
        b = [r for r in R if r["kind"] and r["kind"] != OWN[need] and r["kind"] not in LEFT_OUT.get(need, ())
             and OWN[need] in r["allowed"]]
        if len(a) < MIN_MOVES or len(b) < MIN_MOVES:
            return None
        d = lambda S, p="": mean([r[p + "after"] - r[p + "before"] for r in S])
        gap = d(a) - d(b)
        out["own"].append(d(a)); out["gap"].append(gap); out["net"].append(gap - (d(a, "twin_") - d(b, "twin_")))
    return out


def response(rows, need):
    e = effects(rows, need)
    if e is None or len(e["own"]) < 2:
        return {"pass": False, "why": "too few moves or runs"}
    crit = t_crit(len(e["own"]) - 1)
    res = {k: {"mean": mean(v), "t": tstat(v), "pass": mean(v) <= -SIZE and tstat(v) <= -crit} for k, v in e.items()}
    return {"pass": all(r["pass"] for r in res.values()), "clear_rise": res["own"]["t"] >= crit, "crit": crit, **res}


def judge_need(rows, need):
    s, r = spread(rows), response(rows, need)
    return {"pass": s["pass"] and r["pass"], "spread": s, "response": r}


def verdict(passed):
    n = sum(bool(passed.get(k)) for k in NEEDS)
    return "yes" if n == len(NEEDS) else "partly" if n else "no"


def judge(rows, frozen):
    """Judge the frozen candidates once. `frozen`: {need: candidate or None}; a need without a candidate fails."""
    runs = {r["run"] for r in rows}
    if len(runs) != RUNS:
        raise ValueError(f"refused: {len(runs)} judging runs, the plan fixes {RUNS}")
    if any(not 0 <= r[k] <= 1 for r in rows for k in ("before", "after", "twin_before", "twin_after")):
        raise ValueError("refused: a level is outside 0-1")
    out = {}
    for n in NEEDS:
        R = [r for r in rows if r["need"] == n]
        if frozen.get(n) is None:
            out[n] = {"pass": False, "why": "no candidate met the spread marks in tuning"}
        elif {r["run"] for r in R} != runs:
            raise ValueError(f"refused: {n} is missing in some runs")
        else:
            out[n] = judge_need(R, n)
    return {"needs": out, "verdict": verdict({n: out[n]["pass"] for n in NEEDS})}


def select(options, need):
    """Tuning rule. options: [(candidate, half, rows)] in the plan's order. Among those that meet the spread marks on
    the practice runs, take the lowest t of `net`; a tie goes to the earlier one. None if no option qualifies."""
    best = None
    for name, half, rows in options:
        e = effects(rows, need)
        if e is None or not spread(rows)["pass"]:
            continue
        t = tstat(e["net"])
        if best is None or t < best[0]:
            best = (t, name, half)
    return None if best is None else {"candidate": best[1], "half": best[2], "tuning_t": best[0]}
