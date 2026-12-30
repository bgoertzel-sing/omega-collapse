"""All measures and labels for one set of runs (same model and settings), in both views."""
from __future__ import annotations

from typing import Callable, Dict, List

import numpy as np

from ..metrics.stats import arm_regression
from . import measures as M
from . import rules as R
from .alltext import embed_all
from .blocks import equal_token_vendi

VIEWS = ("equal_utterance", "equal_length")
OURS, BASES = ("R", "D2"), ("B", "P")


def _regression(rows, ref_arm, windows):
    """The paper's regression (arm + interval, errors clustered by run) with 95% intervals added."""
    out = arm_regression(rows, ref_arm, windows=windows)
    for r in out:
        half = R.t_quantile(r["df"], 0.95) * r["se"]
        r["low"], r["high"] = r["coef"] - half, r["coef"] + half
    return out


def analyse(runs: Dict[str, List[dict]], arm: Dict[str, str], create: Callable, count: Callable, encode: Callable,
            rounds: int = 200, ours=OURS, bases=BASES) -> dict:
    """runs: name -> records; arm: name -> arm. Only rounds 1..rounds are used; every run must reach that round.
    Contrasts are made for every arm in `ours` against every arm in `bases`."""
    cut = {n: [r for r in recs if int(r["round"]) <= rounds] for n, recs in runs.items()}
    short = [n for n, recs in cut.items() if max(int(r["round"]) for r in recs) < rounds]
    if short:
        raise ValueError(f"runs that end before round {rounds}: {short}")
    eq = M.equal_utterance(cut)
    out = {"rounds": rounds, "views": {}}
    for view, data in zip(VIEWS, (eq, M.equal_length(eq))):
        curves, summary, Ws, Es = {}, {}, {}, {}
        for n, recs in data.items():
            Ws[n] = embed_all(create, M.window_texts(recs), count)
            Es[n] = embed_all(create, [r["text"] for r in recs], count)
        ref = M.reference_vendi(data, Es)
        for n, recs in data.items():
            c = {**M.distances(Ws[n]), "vendi": M.vendi(recs, Es[n], n), **M.nearest_earlier(recs, Es[n]),
                 **M.words_measures(recs), **M.uptake(recs)}
            curves[n] = c
            lab = R.label_run(c["to_first"], c["vendi"], ref)
            early = R.label_run(c["to_first"][:10], c["vendi"][:10], ref)["label"]
            blocks = equal_token_vendi(n, [r["text"] for r in recs], encode, lambda xs: embed_all(create, xs, count))
            summary[n] = {"arm": arm[n], **lab, "label_first_100_rounds": early, "equal_token_vendi": blocks}
        arms = sorted(set(arm[n] for n in data))
        cross = {a: M.cross_run({n: Ws[n] for n in data if arm[n] == a}) for a in arms
                 if sum(arm[n] == a for n in data) > 1}
        contrasts = {}
        for own in ours:
            for base in bases:
                if own in arms and base in arms:
                    g = {k: R.welch([s[k] for s in summary.values() if s["arm"] == own],
                                    [s[k] for s in summary.values() if s["arm"] == base]) for k in ("late_rise", "low")}
                    contrasts[f"{own}-{base}"] = {**g, "label": R.label_contrast(g["late_rise"], g["low"])}
        regression = {}
        if len(arms) > 1 and all(sum(arm[n] == a for n in data) >= R.MIN_RUNS for a in arms):
            ref_arm = "B" if "B" in arms else arms[0]
            for y in next(iter(curves.values())):
                rows = [{"arm": arm[n], "run_id": n, "window": w + 1, "y": v} for n in data
                        for w, v in enumerate(curves[n][y]) if np.isfinite(v)]
                for span, ws in (("all", None), ("last5", range(rounds // 10 - 4, rounds // 10 + 1))):
                    used = [r for r in rows if ws is None or r["window"] in ws]
                    if {r["arm"] for r in used} != set(arms):
                        got = "not run: an arm has no value in these intervals"
                    elif len({r["y"] for r in used}) == 1:
                        got = "not run: the value is constant"
                    else:
                        got = _regression(rows, ref_arm, ws)
                    regression[f"{y}/{span}"] = got
        k = {len(ix) for r in data.values() for ix in M.by_window(r).values()}
        least = min(sum(M.words(r[i]) for i in ix) for r in data.values() for ix in M.by_window(r).values())
        out["views"][view] = {"messages_per_interval": k.pop(), "fewest_words_in_an_interval": least,
                              "reference_vendi": ref, "curves": curves, "runs": summary, "cross_run": cross,
                              "contrasts": contrasts, "regression": regression}
    a, b = (out["views"][v] for v in VIEWS)
    runs_a = {n: R.both_views(a["runs"][n]["label"], b["runs"][n]["label"]) for n in runs}
    first = {n: R.both_views(*(v["runs"][n]["label_first_100_rounds"] for v in (a, b))) for n in runs}
    names = sorted(set(arm.values()))
    out["question_A"] = {"runs": runs_a, "runs_first_100_rounds": first,
                         "arms": {x: R.label_arm([runs_a[n] for n in runs if arm[n] == x]) for x in names},
                         "arms_first_100_rounds": {x: R.label_arm([first[n] for n in runs if arm[n] == x]) for x in names}}
    both = {c: R.both_views(a["contrasts"][c]["label"], b["contrasts"][c]["label"]) for c in a["contrasts"]}
    out["question_B"] = {"contrasts": both,
                         "arms": {o: R.label_mechanism(both[f"{o}-B"], both[f"{o}-P"]) for o in OURS if f"{o}-B" in both
                                  and f"{o}-P" in both}}
    return out
