"""Pilot GO/NO-GO rule (scoping-design-v2.md, section 4, "Go/no-go after the pilot").

Input: one RunSummary per pilot run (arms A0, A, B, P, D; seeds 0..1),
computed by the metric pipeline. Output: a Decision with the outcome of
each check and the reasons, in order: gate -> transfer -> P check -> GO.

Numbers the design gives are used as written (GO margin 0.03, judge
non-inferiority 0.3, P within +/-0.03 of B). Numbers it leaves open
("late slope ~ 0", "paper's GPT-4-mini range", "B far above A") are set
in Thresholds below with the reason for each; change them there only
before the pilot is run (pre-registration).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence


@dataclass(frozen=True)
class Thresholds:
    go_margin: float = 0.03            # design: D - max(B,P) >= 0.03 (~20% of 0.144)
    judge_noninferiority: float = 0.3  # design: judge quality >= B - 0.3
    p_vs_b_band: float = 0.03          # design: P within +/-0.03 of B
    d_equals_p_band: float = 0.03      # design: NO-GO if D ~ P; same width as GO margin
    # Open in the design; chosen here:
    a0_max_abs_late_slope: float = 0.02  # per 100 rounds; paper late slope 0.0011/100 (SI 2.7)
    a0_within_range: tuple = (0.09, 0.20)  # 0.144 baseline (SI 3.7) +/- ~1/3
    transfer_b_minus_a: float = 0.06     # "far above": 2x the GO margin
    # Pre-registered in S0d (docs/PREREG.md):
    seed_disagreement: float = 0.03      # two seeds whose GO metric differs by >= this -> run a third seed first


# Amendment 2026-12-14 (docs/PREREG.md, "Amendment 2026-12-14: revised A0 gate"): andy for Ben. Added after
# A0 data was seen, before any gpt-4o-mini A/B/P/D data existed. The frozen gate above is unchanged and is
# still computed and reported; when A0 curves are passed to decide(), the revised gate governs.
@dataclass(frozen=True)
class RevisedA0Thresholds:
    name: str = "revised_a0_gate_2026_12_14"
    late_half: tuple = (201, 400)              # a2: pooled late-half slope over rounds 201-400 (SI 2.7 style)
    max_abs_pooled_late_slope: float = 0.02    # a2: |slope| <= 0.02 per 100 rounds
    all_interval_range: tuple = (0.05, 0.35)   # b3: paper's all-interval statistic (SI 3.7 style), every A0 run


@dataclass
class A0Curve:
    """One A0 run's within-run curve: (round_start, round_end, 1 - cos(win_k, win_1)) per interval, interval 1 included."""
    seed: int
    rows: List[tuple]


def revised_a0_gate(curves: Sequence[A0Curve], rt: RevisedA0Thresholds = RevisedA0Thresholds()) -> Dict[str, object]:
    """a2 + b3. Pooled OLS slope over all A0 runs' intervals inside rounds 201-400; all-interval mean per run."""
    import numpy as np
    if not curves:
        raise ValueError("revised A0 gate needs at least one A0 curve")
    lo, hi = rt.late_half
    xs: List[float] = []
    ys: List[float] = []
    per_run = {}
    for c in curves:
        if not c.rows or max(r[1] for r in c.rows) < hi:
            raise ValueError(f"A0 seed {c.seed}: curve does not reach round {hi}")
        vals = [float(r[2]) for r in c.rows]
        late = [((r[0] + r[1]) / 2.0, float(r[2])) for r in c.rows if r[0] >= lo and r[1] <= hi]
        if len(late) < 3:
            raise ValueError(f"A0 seed {c.seed}: fewer than 3 intervals in rounds {lo}-{hi}")
        xs += [x for x, _ in late]
        ys += [y for _, y in late]
        per_run[c.seed] = sum(vals) / len(vals)
    slope = float(np.polyfit(xs, ys, 1)[0] * 100.0)
    a, b = rt.all_interval_range
    slope_ok = abs(slope) <= rt.max_abs_pooled_late_slope
    range_ok = all(a <= v <= b for v in per_run.values())
    return {"name": rt.name, "pooled_late_slope_per100": slope, "a2_pooled_late_slope_ok": slope_ok,
            "all_interval_by_seed": per_run, "b3_all_interval_in_range": range_ok,
            "passed": bool(slope_ok and range_ok)}


@dataclass
class RunSummary:
    arm: str                     # A0, A, B, P, D
    seed: int
    within_late_reanchored: float  # mean over windows 11-20 of 1 - cos(win_k, win_2)
    within_late_first: float       # same, anchored to interval 1 (paper's)
    late_slope_per100: float       # slope of 1 - cos(win_k, win_1) over rounds 101-200, per 100 rounds
    vendi_late: float              # mean normalized Vendi over windows 11-20
    lexical_plateau: bool
    judge_quality: Optional[float]  # mean judge score (coherence/interest), None if not judged
    zero_embedding_ok: bool        # sanity gate: no all-zero vectors, indexed == written


@dataclass
class Decision:
    outcome: str                   # STOP_HARNESS / RESCOPE_TRANSFER / RESCOPE_P / RUN_THIRD_SEED / GO / NO_GO_D_EQUALS_P / NO_GO
    checks: Dict[str, bool] = field(default_factory=dict)
    reasons: List[str] = field(default_factory=list)
    gates: Dict[str, Dict[str, object]] = field(default_factory=dict)  # Amendment 2026-12-14: every gate reported


def _mean(xs: Sequence[float]) -> float:
    xs = list(xs)
    if not xs:
        raise ValueError("no values")
    return sum(xs) / len(xs)


def decide(runs: Sequence[RunSummary], cross_run: Dict[str, float],
           th: Thresholds = Thresholds(), a0_curves: Optional[Sequence[A0Curve]] = None,
           rt: RevisedA0Thresholds = RevisedA0Thresholds()) -> Decision:
    """cross_run: arm -> mean cross-run diversity (1 - cos) over late windows.

    a0_curves None: the frozen gate governs (pre-amendment behaviour, unchanged).
    a0_curves given (Amendment 2026-12-14): both gates are computed and reported in dec.gates; the revised
    gate decides whether to go on. The zero-embedding check is part of both."""
    by: Dict[str, List[RunSummary]] = {}
    for r in runs:
        by.setdefault(r.arm, []).append(r)
    # Gate first: the A0/zero-embedding gate needs only A0, so a gate-only run (A0 alone) can
    # return STOP_HARNESS. Thresholds and order of checks are unchanged; the other arms are
    # required only once the gate has passed.
    if "A0" not in by:
        raise ValueError("missing arm A0")
    dec = Decision(outcome="NO_GO")
    R = dec.reasons

    # 1. Gate
    zero_ok = all(r.zero_embedding_ok for r in runs)
    a0 = by["A0"]
    slope_ok = all(abs(r.late_slope_per100) <= th.a0_max_abs_late_slope for r in a0)
    lo, hi = th.a0_within_range
    range_ok = all(lo <= r.within_late_first <= hi for r in a0)
    dec.checks.update(zero_embedding_ok=zero_ok, a0_plateau=slope_ok, a0_in_paper_range=range_ok)
    frozen_pass = zero_ok and slope_ok and range_ok
    dec.gates["frozen_a0_gate_344c7ae"] = {"outcome": "pass" if frozen_pass else "STOP_HARNESS",
                                           "a0_plateau": slope_ok, "a0_in_paper_range": range_ok,
                                           "zero_embedding_ok": zero_ok}
    if a0_curves is not None:
        rv = revised_a0_gate(a0_curves, rt)
        rv_pass = zero_ok and rv["passed"]
        dec.gates[rt.name] = dict(rv, zero_embedding_ok=zero_ok, outcome="pass" if rv_pass else "STOP_HARNESS")
        dec.checks.update(revised_a2_pooled_late_slope=rv["a2_pooled_late_slope_ok"],
                          revised_b3_all_interval_range=rv["b3_all_interval_in_range"])
        R.append(f"frozen A0 gate (344c7ae): {dec.gates['frozen_a0_gate_344c7ae']['outcome']} (reported, not governing)")
        if not rv_pass:
            dec.outcome = "STOP_HARNESS"
            if not zero_ok:
                R.append("zero-embedding/indexing check failed")
            if not rv["a2_pooled_late_slope_ok"]:
                R.append(f"revised a2: pooled late slope {rv['pooled_late_slope_per100']:.4f} /100r exceeds "
                         f"{rt.max_abs_pooled_late_slope}")
            if not rv["b3_all_interval_in_range"]:
                R.append(f"revised b3: all-interval statistic outside {rt.all_interval_range}: "
                         f"{ {k: round(v, 4) for k, v in rv['all_interval_by_seed'].items()} }")
            return dec
        R.append(f"revised A0 gate ({rt.name}): pass")
    elif not frozen_pass:
        dec.outcome = "STOP_HARNESS"
        if not zero_ok:
            R.append("zero-embedding/indexing check failed in: " + ", ".join(
                f"{r.arm}/s{r.seed}" for r in runs if not r.zero_embedding_ok))
        if not slope_ok:
            R.append(f"A0 late slope not ~0: {[round(r.late_slope_per100, 4) for r in a0]}")
        if not range_ok:
            R.append(f"A0 within-run distance outside {th.a0_within_range}: "
                     f"{[round(r.within_late_first, 4) for r in a0]}")
        return dec
    for need in ("A", "B", "P", "D"):
        if need not in by:
            raise ValueError(f"missing arm {need}")

    a = _mean(r.within_late_reanchored for r in by["A"])
    b = _mean(r.within_late_reanchored for r in by["B"])
    p = _mean(r.within_late_reanchored for r in by["P"])
    # 2. Transfer
    transfer_ok = (b - a) < th.transfer_b_minus_a
    dec.checks["transfer"] = transfer_ok
    if not transfer_ok:
        dec.outcome = "RESCOPE_TRANSFER"
        R.append(f"B - A = {b - a:.4f} >= {th.transfer_b_minus_a}: a topic seed alone prevents collapse")
        return dec
    # 3. P check
    p_ok = abs(p - b) <= th.p_vs_b_band
    dec.checks["p_near_b"] = p_ok
    if not p_ok and p > b:
        dec.outcome = "RESCOPE_P"
        R.append(f"P - B = {p - b:.4f} > {th.p_vs_b_band}: the paper's packing result does not transfer")
        return dec
    if not p_ok:
        R.append(f"note: P - B = {p - b:.4f} (P below B by more than the band); continuing")

    # 4. GO
    seeds = sorted({r.seed for r in by["D"]})
    margins = {}
    for s in seeds:
        def one(arm: str) -> float:
            v = [r.within_late_reanchored for r in by[arm] if r.seed == s]
            if len(v) != 1:
                raise ValueError(f"arm {arm} seed {s}: expected 1 run, got {len(v)}")
            return v[0]
        margins[s] = one("D") - max(one("B"), one("P"))
    spread = max(margins.values()) - min(margins.values())
    seeds_agree = len(seeds) >= 3 or round(spread, 9) < th.seed_disagreement
    dec.checks["seeds_agree"] = seeds_agree
    if not seeds_agree:
        dec.outcome = "RUN_THIRD_SEED"
        R.append("D - max(B,P) by seed: " + ", ".join(f"s{s}={m:+.4f}" for s, m in margins.items())
                 + f"; seeds differ by {spread:.4f} >= {th.seed_disagreement}: run a third seed before deciding")
        return dec
    margin_ok = all(m >= th.go_margin for m in margins.values())
    cross_ok = cross_run["D"] >= cross_run["B"]
    vd = _mean(r.vendi_late for r in by["D"])
    vendi_ok = vd >= max(_mean(r.vendi_late for r in by["B"]), _mean(r.vendi_late for r in by["P"]))
    lex_ok = not any(r.lexical_plateau for r in by["D"])
    jd = [r.judge_quality for r in by["D"]]
    jb = [r.judge_quality for r in by["B"]]
    if any(j is None for j in jd + jb):
        judge_ok = False
        R.append("judge scores missing for B or D: GO cannot be granted")
    else:
        judge_ok = _mean(jd) >= _mean(jb) - th.judge_noninferiority
    dec.checks.update(margin_all_seeds=margin_ok, cross_run_d_ge_b=cross_ok, vendi_d_ge_max_bp=vendi_ok,
                      no_lexical_plateau=lex_ok, judge_noninferior=judge_ok)
    R.append("D - max(B,P) by seed: " + ", ".join(f"s{s}={m:+.4f}" for s, m in margins.items()))
    if margin_ok and cross_ok and vendi_ok and lex_ok and judge_ok:
        dec.outcome = "GO"
        return dec
    d = _mean(r.within_late_reanchored for r in by["D"])
    if abs(d - p) < th.d_equals_p_band:
        dec.outcome = "NO_GO_D_EQUALS_P"
        R.append(f"D - P = {d - p:+.4f}: D is one more context controller; write up as a negative result")
    else:
        dec.outcome = "NO_GO"
        R.append("failed: " + ", ".join(k for k in ("margin_all_seeds", "cross_run_d_ge_b", "vendi_d_ge_max_bp",
                                                   "no_lexical_plateau", "judge_noninferior") if not dec.checks[k]))
    return dec
