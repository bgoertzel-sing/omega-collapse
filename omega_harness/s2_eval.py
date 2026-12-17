"""S2 evaluation: the amended S2 rule applied mechanically (ACCELERATED.md s4 as andy amended it on 2026-12-16).

Order t-2026-12-16-omega-collapse-arm-r-eval, Do 2-5. Input: a results folder with one directory per run (arm x topic x
seed), each holding transcript.jsonl (docs/INTERFACES.md s1), gate.json, flags.json or omega_run.json (the topic), and
optionally judge.json (or <judge-dir>/<run_id>/judge.json) and controller_log.jsonl. Output: every metric and condition
per arm, the three Holm-corrected comparisons, and the tier with its reason; everything again on an equal-utterance
version of every run (sensitivity analysis).

The paper's metrics are NOT re-implemented here. Per run, omega_collapse.eval.pipeline.score_run (the S1 scoring code)
gives within_late_reanchored, vendi_late, the lexical plateau, the gate and the Vendi QC; the per-window values the
regression needs come from the same functions score_run calls (semantic.within_run, semantic.reanchored), and each
run's late mean of them is checked against score_run's within_late_reanchored (refused if they differ). Cross-run is
pipeline.cross_by_arm, applied per topic. The regression is metrics.stats.arm_regression (the port of the paper's
run_factorwise_window_regressions.py: y ~ C(arm) + C(window), cluster-robust by run, t with G-1 df, Holm).

Rule (frozen text in ACCELERATED.md s4; choices this code makes where the text is silent are marked CHOICE):
- Primary: D2 above each of B, P and R by >= 0.03 on within_late_reanchored in the arm-level regression, Holm-corrected
  over the three comparisons. One regression on the late windows (11-20) of the valid runs of arms B, P, R, D2 with
  D2 as the reference; the comparison D2 - X is minus X's coefficient. The margin itself is tested: for each X the
  one-sided t-test of H0: D2 - X <= 0.03 (t = (diff - 0.03) / se, cluster-robust se, G-1 df), Holm-adjusted over the
  three comparisons; D2 beats X iff that adjusted p is < alpha (so an estimate of exactly 0.03 never passes). The
  zero-null p-values (raw and Holm) are printed as a diagnostic only; they decide nothing. CHOICE: alpha 0.05.
- Conditions (D2 against arm means over valid runs): cross-run not below B (cross-run per topic, then the mean over
  topics: CHOICE, because pooling runs of different topics would count topic differences as diversity); Vendi not
  below max(B, P); judge quality >= B - 0.3; late idea count (judge "ideas", the judge's distinct-idea count per
  excerpt over late windows) > max(B, P); on-topic: mean late on-topic similarity of D2 >= B's - m; no D2 run with a
  lexical plateau. A missing judge score or a missing m fails the condition (never assumed).
- Tiers: Full = all three comparisons and every condition. Partial = beats B and P, not R, and every condition
  (CHOICE: the conditions also bind Partial, since none of them involves R). Null = anything else.
- Engine-failure rule: a run with more than 2% failed controller turns is invalid (pre-registered: re-run once).
  Failed turns come from controller_log.jsonl through drive_hook.count_controller_turns (one turn per main-turn
  decision; a turn is failed when the decision raised or when an agenda-extractor or sensor call failed since the
  previous decision; trailing extractor/sensor failures count as one more failed turn), else from flags.json
  provider_flags.controller_turns {"turns", "failed"}. A controller arm (D2, R, D) with
  neither is invalid too (unknown is not zero). Invalid runs (this rule, a failed gate, Vendi QC) are left out and
  listed; while any run is invalid the tier is printed as PENDING_RERUN with the tier over the valid runs beside it.
- On-topic similarity (Do 3): per late window, cos(within-run window vector, embedding of the run's topic seed), both
  from semantic.within_run's embedding path on the evaluation embedder; the run value is the late-window mean.
- Equal-utterance sensitivity (Do 4): every run is thinned so that, in each 10-round interval w, every run has exactly
  k[w] utterances, k[w] = the smallest count of interval w over all runs evaluated (CHOICE: per interval rather than
  one k for all intervals, so one short interval does not thin every other interval below Vendi's rarefaction size
  30; there is no floor, so equality always holds). An interval below 30 is then short in every run alike and
  score_run's short-window rule (at most two short late windows) applies to all of them; a run it refuses is listed
  as unscorable in the equal-utterance column. After thinning, every run's interval counts are checked against k and
  the evaluation refuses on any difference. Selection is deterministic: round-robin over the interval's rounds, in
  transcript order. Every metric is recomputed on the thinned
  transcripts, the judge metrics included: nothing is copied from the full runs except the run's validity inputs
  (gate.json, flags.json/omega_run.json for the topic, controller_log.jsonl). Judge quality and idea count on the
  thinned runs come from omega_collapse.eval.judge_runs.judge_all (the S1 judge code, same reference arm, windows and
  seed) run on the thinned folder, either live (judge_llm / --judge-equal-model) or read from --judge-equal-dir
  (judge.json files produced by judge_runs on the folder written by --write-equalized). Without either, the
  equal-utterance judge cells are "not computed" and the judge and idea conditions are NOT EVALUATED there.

CLI:
  python -m omega_harness.s2_eval --results DIR --cache-dir C --margin-m 0.02 [--judge-dir J]
      [--judge-equal-dir JE | --judge-equal-model M --judge-base-url U --judge-key-env K] [--write-equalized DIR]
      [--fake-embed |
      --local-model WhereIsAI/UAE-Large-V1 | --cross-check-model M --dim N --base-url U --key-env K] [--out res.json]
Exit code 0 with a tier; 3 when the tier is not decidable (missing arm, missing m) or runs are invalid.
"""
from __future__ import annotations

import argparse
import json
import math
import shutil
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Sequence

import numpy as np

from omega_collapse.eval import pipeline
from omega_collapse.metrics import semantic, stats, vendi
from omega_collapse.metrics.utterances import normalize_message_text

TARGET = "D2"
COMPARATORS = ("B", "P", "R")
CONTROLLER_ARMS = ("D2", "R", "D")
WINDOW_ROUNDS = 10


@dataclass(frozen=True)
class S2Rule:
    margin: float = 0.03                 # D2 - X >= 0.03 on the primary metric (ACCELERATED.md s4)
    alpha: float = 0.05                  # CHOICE: Holm family-wise alpha over the three comparisons
    judge_noninferiority: float = 0.3    # judge quality >= B - 0.3
    max_failed_turn_share: float = 0.02  # engine-failure rule: > 2% failed controller turns -> invalid


# ───────────────────────── run discovery and per-run inputs ─────────────────────────
def find_runs(results: Path) -> List[Path]:
    """Every directory under results holding a transcript.jsonl; direct children are also found when they are
    symlinks (rglob does not follow them), so a results folder can be assembled from links to existing runs."""
    found = {p.parent for p in Path(results).rglob("transcript.jsonl")}
    found |= {p for p in Path(results).iterdir() if p.is_dir() and (p / "transcript.jsonl").exists()}
    return sorted(found, key=lambda p: p.name)


def run_topic(run_dir: Path) -> Optional[str]:
    for name in ("flags.json", "omega_run.json"):
        p = run_dir / name
        if p.exists():
            try:
                t = json.loads(p.read_text()).get("topic")
            except (OSError, ValueError):
                t = None
            if t:
                return str(t)
    return None


def run_judge(run_dir: Path, judge_dir: Optional[Path]) -> Optional[dict]:
    for p in ([judge_dir / run_dir.name / "judge.json"] if judge_dir else []) + [run_dir / "judge.json"]:
        if p.exists():
            d = json.loads(p.read_text())
            return {"quality": float(d["quality"]), "ideas": float(d["ideas"]) if d.get("ideas") is not None else None}
    return None


def controller_turns(run_dir: Path) -> Optional[dict]:
    """{"turns", "failed"} from controller_log.jsonl (drive_hook.count_controller_turns: extractor and sensor
    failures count), else flags.json provider_flags.controller_turns, else None."""
    from .drive_hook import count_controller_turns
    p = run_dir / "controller_log.jsonl"
    if p.exists():
        events = [json.loads(l) for l in p.read_text().splitlines() if l.strip()]
        return {**count_controller_turns(events), "source": p.name}
    f = run_dir / "flags.json"
    if f.exists():
        ct = ((json.loads(f.read_text()).get("provider_flags") or {}).get("controller_turns"))
        if ct and "turns" in ct and "failed" in ct:
            return {"turns": int(ct["turns"]), "failed": int(ct["failed"]), "source": "flags.json"}
    return None


def engine_check(arm: str, ct: Optional[dict], rule: S2Rule) -> tuple:
    if ct is None:
        if arm in CONTROLLER_ARMS:
            return False, None, f"controller arm {arm} without a failed-turn count (controller_log.jsonl / flags.json)"
        return True, None, "no controller"
    share = ct["failed"] / ct["turns"] if ct["turns"] else (0.0 if ct["failed"] == 0 else 1.0)
    ok = share <= rule.max_failed_turn_share
    return ok, share, (f"failed controller turns {ct['failed']}/{ct['turns']} = {share:.2%}"
                       + ("" if ok else f" > {rule.max_failed_turn_share:.0%}: run invalid (re-run once)"))


# ───────────────────────── per-window values from the paper's code ─────────────────────────
def window_values(log: str, embedder, name: str, topic: Optional[str]) -> dict:
    """Per within-run window: re-anchored distance (1 - cos to interval 2) and on-topic similarity (cos to the topic
    seed), both on semantic.within_run's window vectors; the late means; and the late window ids."""
    w = semantic.within_run(log, embedder, name)
    rows = w["rows"]
    re2 = semantic.reanchored(w["vectors"], 2)
    topic_sim = None
    if topic:
        tv = semantic.embed_windows_within(embedder, [topic])[0]
        topic_sim = (w["vectors"] @ tv).astype(float)
    late = [r["window_index"] for r in rows if r["round_start"] >= pipeline.LATE[0] and r["round_end"] <= pipeline.LATE[1]]
    return {"rows": rows, "reanchored": [float(x) for x in re2],
            "reanchored_late": semantic.late_window(rows, re2, *pipeline.LATE),
            "on_topic": None if topic_sim is None else [float(x) for x in topic_sim],
            "on_topic_late": None if topic_sim is None else semantic.late_window(rows, topic_sim, *pipeline.LATE),
            "late_windows": late}


def on_topic_late(run_dir: Path, embedder, topic: Optional[str] = None) -> float:
    """Late-window on-topic similarity of one run (used by tools/s2_eval/on_topic_margin.py)."""
    utts, rounds = pipeline.read_transcript_jsonl(run_dir / "transcript.jsonl")
    log = pipeline.render_paper_log(utts, rounds)
    t = topic or run_topic(run_dir)
    if not t:
        raise ValueError(f"{run_dir}: topic unknown (flags.json / omega_run.json)")
    return float(window_values(log, embedder, run_dir.name, t)["on_topic_late"])


def score_one(run_dir: Path, embedder, judge_dir: Optional[Path], rule: S2Rule) -> dict:
    s = pipeline.score_run(run_dir, embedder)
    topic = run_topic(run_dir)
    wv = window_values(s["_log"], embedder, s["run_id"], topic)
    if not (abs(wv["reanchored_late"] - s["within_late_reanchored"]) <= 1e-9):
        raise ValueError(f"{run_dir.name}: per-window re-anchored late mean {wv['reanchored_late']} != score_run's "
                         f"{s['within_late_reanchored']}")
    j = run_judge(run_dir, judge_dir)
    ct = controller_turns(run_dir)
    eng_ok, share, eng_why = engine_check(str(s["arm"]), ct, rule)
    valid = bool(s["gate_ok"]) and bool(s["vendi_qc_ok"]) and eng_ok
    why = [] if valid else ([f"gate: {s['gate_reason']}"] if not s["gate_ok"] else []) + \
        (["Vendi QC failed"] if not s["vendi_qc_ok"] else []) + ([eng_why] if not eng_ok else [])
    return {"run_id": s["run_id"], "arm": str(s["arm"]), "seed": s["seed"], "topic": topic,
            "n_utterances": s["n_utterances"],
            "within_late_reanchored": float(s["within_late_reanchored"]), "vendi_late": float(s["vendi_late"]),
            "lexical_plateau": bool(s["lexical"]["plateau"]), "on_topic_late": wv["on_topic_late"],
            "judge_quality": None if j is None else j["quality"], "ideas_late": None if j is None else j["ideas"],
            "controller_turns": ct, "failed_turn_share": share, "engine_note": eng_why,
            "gate_ok": bool(s["gate_ok"]), "vendi_qc_ok": bool(s["vendi_qc_ok"]), "valid": valid, "invalid_reasons": why,
            "_log": s["_log"],
            "_y": [{"run_id": s["run_id"], "arm": str(s["arm"]), "window": r["window_index"], "y": v}
                   for r, v in zip(wv["rows"], wv["reanchored"]) if r["window_index"] in wv["late_windows"]]}


# ───────────────────────── equal-utterance transcripts ─────────────────────────
def _records(run_dir: Path) -> List[dict]:
    out = []
    for line in (run_dir / "transcript.jsonl").read_text(encoding="utf-8").splitlines():
        if line.strip():
            r = json.loads(line)
            if normalize_message_text(str(r.get("text") or "")):     # as read_transcript_jsonl: empty texts dropped
                out.append(r)
    return out


def interval_counts(run_dir: Path) -> Dict[int, int]:
    c: Dict[int, int] = {}
    for r in _records(run_dir):
        w = (int(r["round"]) - 1) // WINDOW_ROUNDS + 1
        c[w] = c.get(w, 0) + 1
    return c


def equalize(records: Sequence[dict], k: Dict[int, int]) -> List[dict]:
    """Keep exactly k[w] utterances in each 10-round interval w: round-robin over the interval's rounds, transcript
    order within a round. Output in the original transcript order. Refuses (ValueError) an interval with fewer than
    k[w] utterances or one missing from k, so the result can never be silently unequal (review 2 finding 1)."""
    by_w: Dict[int, Dict[int, List[int]]] = {}
    for i, r in enumerate(records):
        rnd = int(r["round"])
        by_w.setdefault((rnd - 1) // WINDOW_ROUNDS + 1, {}).setdefault(rnd, []).append(i)
    keep = set()
    for w, rounds in by_w.items():
        if w not in k:
            raise ValueError(f"interval {w} has no target count in k")
        idx = [i for rr in rounds.values() for i in rr]
        if len(idx) < k[w]:
            raise ValueError(f"interval {w} has {len(idx)} utterances, fewer than its target {k[w]}")
        if len(idx) == k[w]:
            keep.update(idx)
            continue
        k_w = k[w]
        queues = [list(rounds[r]) for r in sorted(rounds)]
        taken = 0
        while taken < k_w:
            for q in queues:
                if q and taken < k_w:
                    keep.add(q.pop(0))
                    taken += 1
    return [records[i] for i in sorted(keep)]


def equal_k(run_dirs: Sequence[Path]) -> Dict[int, int]:
    """k[w] = the smallest count of interval w over all runs evaluated (an interval absent from a run counts 0), so
    every run can be thinned to exactly k[w] in every interval w. No floor: an interval below Vendi's rarefaction size
    in one run is thinned to that size in every run, and score_run's short-window rule then applies to all runs alike."""
    counts = [interval_counts(d) for d in run_dirs]
    ws = sorted(set().union(*counts)) if counts else []
    return {w: min(c.get(w, 0) for c in counts) for w in ws}


def check_equalized(eq_dirs: Sequence[Path], k: Dict[int, int]) -> None:
    """Structural check (sanity gate): every thinned run has exactly k[w] utterances in every interval w."""
    for d in eq_dirs:
        got = interval_counts(d)
        want = {w: n for w, n in k.items() if n > 0}
        if got != want:
            bad = {w: (got.get(w, 0), want.get(w, 0)) for w in set(got) | set(want) if got.get(w, 0) != want.get(w, 0)}
            raise ValueError(f"{d.name}: equal-utterance thinning left unequal intervals {{w: (got, want)}} {bad}")


def write_equalized(run_dir: Path, dest_root: Path, k: Dict[int, int]) -> Path:
    d = dest_root / run_dir.name
    d.mkdir(parents=True, exist_ok=True)
    with open(d / "transcript.jsonl", "w", encoding="utf-8") as f:
        for r in equalize(_records(run_dir), k):
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    (d / "judge.json").unlink(missing_ok=True)       # a judge.json left from an earlier thinning is not for this one
    for name in ("gate.json", "flags.json", "omega_run.json", "controller_log.jsonl"):     # validity inputs only
        if (run_dir / name).exists():
            shutil.copy2(run_dir / name, d / name)
    return d


# ───────────────────────── arm level ─────────────────────────
def _mean(xs):
    xs = [float(x) for x in xs if x is not None and not (isinstance(x, float) and math.isnan(x))]
    return float(np.mean(xs)) if xs else None


def cross_by_arm_per_topic(scored: Sequence[dict], embedder) -> Dict[str, Optional[float]]:
    """pipeline.cross_by_arm on each topic's runs, then the mean over topics (CHOICE, see module docstring)."""
    per: Dict[str, List[float]] = {}
    for t in sorted({str(s["topic"]) for s in scored}):
        sub = [{"run_id": s["run_id"], "arm": s["arm"], "_log": s["_log"]} for s in scored if str(s["topic"]) == t]
        for arm, v in pipeline.cross_by_arm(sub, embedder).items():
            if not math.isnan(v):
                per.setdefault(arm, []).append(v)
    return {a: float(np.mean(v)) for a, v in per.items()}


def comparisons(scored: Sequence[dict], rule: S2Rule) -> dict:
    """The three comparisons D2 - X (X in B, P, R) in one arm_regression with reference D2, Holm over the three."""
    arms_here = {s["arm"] for s in scored}
    missing = [a for a in (TARGET,) + COMPARATORS if a not in arms_here]
    if missing:
        return {"available": False, "missing_arms": missing, "rows": {}}
    ys = [y for s in scored if s["arm"] in (TARGET,) + COMPARATORS for y in s["_y"]]
    reg = stats.arm_regression(ys, ref=TARGET)
    out = {}
    for r in reg:
        diff, se, df = -float(r["coef"]), float(r["se"]), int(r["df"])
        ts = (diff - rule.margin) / se if se > 0 else (math.inf if diff > rule.margin else -math.inf)
        p2 = stats.t_two_sided_p(ts, df)
        p_one = p2 / 2.0 if ts > 0 else 1.0 - p2 / 2.0          # H0: diff <= margin
        out[r["arm"]] = {"diff": diff, "se": se, "df": df, "t": -float(r["t"]), "p_raw": float(r["p_raw"]),
                         "p_holm": float(r["p_holm"]), "p_shifted_raw": p_one, "n_obs": r["n_obs"],
                         "n_clusters": r["n_clusters"]}
    for a, p in zip(list(out), stats.holm_adjust([out[a]["p_shifted_raw"] for a in out])):
        out[a]["p_shifted_holm"] = p
    for a, r in out.items():
        r["pass"] = bool(r["p_shifted_holm"] < rule.alpha)
    return {"available": True, "missing_arms": [], "rows": out}


def arm_table(scored: Sequence[dict], cross: Dict[str, float]) -> Dict[str, dict]:
    tab = {}
    for a in sorted({s["arm"] for s in scored}):
        ss = [s for s in scored if s["arm"] == a]
        tab[a] = {"n_runs": len(ss), "within_late_reanchored": _mean(s["within_late_reanchored"] for s in ss),
                  "vendi_late": _mean(s["vendi_late"] for s in ss), "cross_run": cross.get(a),
                  "judge_quality": _mean(s["judge_quality"] for s in ss) if all(s["judge_quality"] is not None for s in ss) else None,
                  "ideas_late": _mean(s["ideas_late"] for s in ss) if all(s["ideas_late"] is not None for s in ss) else None,
                  "on_topic_late": _mean(s["on_topic_late"] for s in ss) if all(s["on_topic_late"] is not None for s in ss) else None,
                  "any_lexical_plateau": any(s["lexical_plateau"] for s in ss),
                  "topics": sorted({str(s["topic"]) for s in ss})}
    return tab


def conditions(tab: Dict[str, dict], m: Optional[float], rule: S2Rule) -> Dict[str, dict]:
    d, b, p = tab.get(TARGET), tab.get("B"), tab.get("P")
    out = {}

    def put(name, ok, detail):
        out[name] = {"pass": bool(ok) if ok is not None else False, "evaluated": ok is not None, "detail": detail}
    if d is None or b is None or p is None:
        for n in ("cross_run_not_below_B", "vendi_not_below_max_BP", "judge_within_0.3_of_B", "ideas_above_max_BP",
                  "on_topic_guard", "no_lexical_plateau"):
            put(n, None, f"arm missing: {[x for x, v in ((TARGET, d), ('B', b), ('P', p)) if v is None]}")
        return out

    def num(v):
        return "missing" if v is None else f"{v:.4f}"
    cd, cb = d["cross_run"], b["cross_run"]
    put("cross_run_not_below_B", None if cd is None or cb is None else cd >= cb, f"D2 {num(cd)} vs B {num(cb)}")
    vmax = max(b["vendi_late"], p["vendi_late"])
    put("vendi_not_below_max_BP", d["vendi_late"] >= vmax, f"D2 {num(d['vendi_late'])} vs max(B,P) {num(vmax)}")
    jd, jb = d["judge_quality"], b["judge_quality"]
    put("judge_within_0.3_of_B", None if jd is None or jb is None else jd >= jb - rule.judge_noninferiority,
        f"D2 {num(jd)} vs B {num(jb)} - {rule.judge_noninferiority}")
    idd, ib, ip = d["ideas_late"], b["ideas_late"], p["ideas_late"]
    imax = None if ib is None or ip is None else max(ib, ip)
    put("ideas_above_max_BP", None if idd is None or imax is None else idd > imax, f"D2 {num(idd)} vs max(B,P) {num(imax)}")
    od, ob = d["on_topic_late"], b["on_topic_late"]
    put("on_topic_guard", None if od is None or ob is None or m is None else od >= ob - m,
        f"D2 {num(od)} vs B {num(ob)} - m ({'not given' if m is None else f'{m:.4f}'})")
    put("no_lexical_plateau", not d["any_lexical_plateau"], f"D2 runs with a plateau: {d['any_lexical_plateau']}")
    return out


def tier(comp: dict, conds: Dict[str, dict]) -> tuple:
    if not comp["available"]:
        return "NOT_DECIDABLE", f"arms missing: {comp['missing_arms']}"
    not_eval = [k for k, v in conds.items() if not v["evaluated"]]
    beats = {a: comp["rows"][a]["pass"] for a in COMPARATORS}
    failed = [k for k, v in conds.items() if not v["pass"]]
    b_str = ", ".join(f"{a}: {'yes' if v else 'no'}" for a, v in beats.items())
    if not_eval:
        return "NOT_DECIDABLE", f"conditions not evaluable: {not_eval} (beats {b_str})"
    if all(beats.values()) and not failed:
        return "Full", f"D2 beats B, P and R, every condition holds"
    if beats["B"] and beats["P"] and not beats["R"] and not failed:
        return "Partial", f"D2 beats B and P but not R, every condition holds: the move menu helps, goal-driven choice is not shown"
    why = []
    if not (beats["B"] and beats["P"]):
        why.append(f"primary comparisons: {b_str}")
    if failed:
        why.append(f"conditions failed: {failed}")
    if not why:
        why.append(f"beats {b_str}")
    return "Null", "; ".join(why)


def evaluate_set(run_dirs: Sequence[Path], embedder, judge_dir, m, rule: S2Rule) -> dict:
    scored, unscorable = [], []
    for r in run_dirs:
        try:
            scored.append(score_one(r, embedder, judge_dir, rule))
        except ValueError as e:
            unscorable.append({"run_id": r.name, "error": str(e)})
    valid = [s for s in scored if s["valid"]]
    invalid = [{"run_id": s["run_id"], "arm": s["arm"], "reasons": s["invalid_reasons"]} for s in scored if not s["valid"]]
    cross = cross_by_arm_per_topic(valid, embedder)
    tab = arm_table(valid, cross)
    comp = comparisons(valid, rule)
    conds = conditions(tab, m, rule)
    t, why = tier(comp, conds)
    headline = t
    if invalid or unscorable:
        headline = "PENDING_RERUN"
        why = (f"invalid runs {[x['run_id'] for x in invalid]}" + (f", unscorable {[x['run_id'] for x in unscorable]}"
               if unscorable else "") + f": re-run once (pre-registered). Over the valid runs only: {t} ({why})")
    return {"tier": headline, "tier_valid_runs_only": t, "reason": why, "comparisons": comp, "conditions": conds,
            "arms": tab, "runs": [{k: v for k, v in s.items() if not k.startswith("_")} for s in scored],
            "invalid_runs": invalid, "unscorable_runs": unscorable}


JUDGE_REF_ARM, JUDGE_WINDOWS, JUDGE_SEED = "B", 5, 0     # judge_runs.judge_all defaults, as for the full runs


def judge_equalized(eq_root: Path, judge_llm) -> dict:
    """The S1 judge (judge_runs.judge_all) on the thinned runs; writes judge.json into each thinned run dir."""
    from omega_collapse.eval.judge_runs import judge_all
    return judge_all(eq_root, judge_llm, JUDGE_REF_ARM, JUDGE_WINDOWS, JUDGE_SEED)


def evaluate(results: Path, embedder, judge_dir: Optional[Path] = None, m: Optional[float] = None,
             rule: S2Rule = S2Rule(), equal_utterance: bool = True, judge_llm=None,
             judge_equal_dir: Optional[Path] = None, write_equalized_to: Optional[Path] = None) -> dict:
    runs = find_runs(results)
    if not runs:
        raise ValueError(f"no runs under {results}")
    res = {"rule": rule.__dict__, "m": m, "results": str(results), "n_run_dirs": len(runs)}
    res["full"] = evaluate_set(runs, embedder, judge_dir, m, rule)
    if equal_utterance:
        k = equal_k(runs)
        if judge_equal_dir is not None and write_equalized_to is not None and \
                Path(judge_equal_dir).resolve() == Path(write_equalized_to).resolve():
            raise ValueError("--judge-equal-dir must differ from --write-equalized (re-thinning removes judge.json)")
        with tempfile.TemporaryDirectory(prefix="s2eq_") as tmp:
            root = Path(write_equalized_to) if write_equalized_to else Path(tmp)
            eq = [write_equalized(r, root, k) for r in runs]
            check_equalized(eq, k)
            if judge_llm is not None:
                judge_equalized(root, judge_llm)
                source = "judge_runs.judge_all run on the thinned transcripts in this evaluation"
            elif judge_equal_dir is not None:
                source = f"judge.json files for the thinned transcripts read from {judge_equal_dir}"
            else:
                source = "not computed (no judge for the thinned transcripts): judge cells empty, conditions NOT EVALUATED"
            res["equal_utterance"] = evaluate_set(eq, embedder, judge_equal_dir, m, rule)
        res["equal_utterance"]["k_per_interval"] = {str(w): n for w, n in k.items()}
        res["equal_utterance"]["judge_source"] = source
    return res


# ───────────────────────── report ─────────────────────────
def _f(v, nd=4):
    return "-" if v is None else (f"{v:.{nd}f}" if isinstance(v, float) else str(v))


def _k_text(k: Dict[str, int]) -> str:
    vals = set(k.values())
    if len(vals) == 1:
        return f"k = {vals.pop()} per interval in every run"
    return "k per interval, the same in every run: " + ", ".join(f"{w}:{n}" for w, n in k.items())


def report(res: dict) -> str:
    F, E = res["full"], res.get("equal_utterance")
    L = [f"S2 evaluation of {res['results']} ({res['n_run_dirs']} run dirs); rule {res['rule']}; m = {_f(res['m'])}"]
    L.append(f"TIER: {F['tier']}  ({F['reason']})")
    if E:
        L.append(f"equal-utterance sensitivity ({_k_text(E['k_per_interval'])}): TIER {E['tier']}  ({E['reason']})")
        L.append(f"equal-utterance judge quality and idea counts: {E['judge_source']}")
    L.append("")
    L.append("Primary comparisons, D2 - X on within_late_reanchored (late windows 11-20): one-sided test of "
             "H0 D2 - X <= margin, Holm over the three (p_margin_holm decides; p0_holm, the zero-null, is a "
             "diagnostic) [full | equal-utterance]:")
    for a in COMPARATORS:
        rows = []
        for blk in (F, E):
            if blk is None:
                continue
            c = blk["comparisons"]
            if not c["available"] or a not in c["rows"]:
                rows.append(f"n/a (missing arms {c['missing_arms']})")
                continue
            r = c["rows"][a]
            rows.append(f"diff {r['diff']:+.4f} se {r['se']:.4f} p_margin_holm {r['p_shifted_holm']:.4g} "
                        f"(p0_holm {r['p_holm']:.4g}) -> {'PASS' if r['pass'] else 'fail'}")
        L.append(f"  vs {a}: " + " | ".join(rows))
    L.append("")
    L.append("Conditions [full | equal-utterance]:")
    for k in F["conditions"]:
        cells = []
        for blk in (F, E):
            if blk is None:
                continue
            v = blk["conditions"][k]
            cells.append(("PASS" if v["pass"] else ("fail" if v["evaluated"] else "NOT EVALUATED")) + f" ({v['detail']})")
        L.append(f"  {k}: " + " | ".join(cells))
    L.append("")
    cols = ("n_runs", "within_late_reanchored", "vendi_late", "cross_run", "judge_quality", "ideas_late",
            "on_topic_late", "any_lexical_plateau")
    L.append("Arm means over valid runs, each cell full / equal-utterance:")
    L.append("  arm  " + "  ".join(cols))
    for a, t in F["arms"].items():
        e = (E or {}).get("arms", {}).get(a, {})
        L.append(f"  {a:4} " + "  ".join(f"{_f(t[c])}/{_f(e.get(c))}" for c in cols))
    L.append("")
    L.append("Runs [valid; failed-turn share; invalid reasons]:")
    for s in F["runs"]:
        L.append(f"  {s['run_id']}: arm {s['arm']} topic {s['topic']!r} seed {s['seed']} valid={s['valid']} "
                 f"failed_turns={_f(s['failed_turn_share'])} {s['invalid_reasons'] or ''}")
    for blk, tag in ((F, "full"), (E, "equal-utterance")):
        if blk and blk["unscorable_runs"]:
            L.append(f"  unscorable ({tag}): {blk['unscorable_runs']}")
    return "\n".join(L) + "\n"


def load_local_embedder(model: str):
    """tools/s2_eval/local_embed.py:LocalSTEmbeddings (loaded by path; tools/ is not a package)."""
    import importlib.util
    p = Path(__file__).resolve().parents[1] / "tools" / "s2_eval" / "local_embed.py"
    spec = importlib.util.spec_from_file_location("s2_local_embed", p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.LocalSTEmbeddings(model)


def margin_from_file(path: Path, served_model: str) -> tuple:
    """m from an on_topic_margin.py output, refused when it was computed on another embedder than this evaluation's:
    an on-topic margin is a cosine difference and means nothing in a different embedding space."""
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    if d.get("embedder") != served_model:
        raise SystemExit(f"{path}: m was computed on embedder {d.get('embedder')!r}, but this evaluation embeds with "
                         f"{served_model!r}; recompute m on the evaluation embedder")
    return float(d["m"]), f"{path} (embedder {served_model})"


def make_embedder(a) -> object:
    from omega_collapse.metrics.embed import CachedEmbeddings
    if a.fake_embed:
        from omega_collapse.metrics.fake_embed import FakeEmbeddingsClient
        return CachedEmbeddings(FakeEmbeddingsClient(), a.cache_dir)
    if a.local_model:
        client = load_local_embedder(a.local_model)
        return CachedEmbeddings(client, a.cache_dir, dim=client.dim, served_model=f"local:{a.local_model}")
    import os
    from openai import OpenAI
    client = OpenAI(base_url=a.base_url or None, max_retries=8, api_key=os.environ[a.key_env]).embeddings
    return CachedEmbeddings(client, a.cache_dir, dim=a.dim, served_model=a.cross_check_model or None)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--results", type=Path, required=True)
    ap.add_argument("--cache-dir", type=Path, required=True)
    ap.add_argument("--judge-dir", type=Path, default=None)
    ap.add_argument("--margin-m", type=float, default=None, help="on-topic margin m (fixed at the freeze)")
    ap.add_argument("--margin-file", type=Path, default=None,
                    help="on_topic_margin.py output: m and the embedder it was computed on; refused unless that "
                         "embedder is this evaluation's embedder (review 2 finding 2)")
    ap.add_argument("--judge-equal-dir", type=Path, default=None,
                    help="<dir>/<run_id>/judge.json for the THINNED runs (judge_runs on --write-equalized output)")
    ap.add_argument("--judge-equal-model", default="", help="judge the thinned runs live with this model")
    ap.add_argument("--judge-base-url", default="")
    ap.add_argument("--judge-key-env", default="JUDGE_API_KEY")
    ap.add_argument("--write-equalized", type=Path, default=None, help="keep the thinned runs in this folder")
    ap.add_argument("--alpha", type=float, default=0.05)
    ap.add_argument("--no-equal-utterance", action="store_true")
    ap.add_argument("--fake-embed", action="store_true")
    ap.add_argument("--local-model", default="", help="sentence-transformers model run locally (e.g. WhereIsAI/UAE-Large-V1)")
    ap.add_argument("--cross-check-model", default="")
    ap.add_argument("--dim", type=int, default=3072)
    ap.add_argument("--base-url", default="")
    ap.add_argument("--key-env", default="OPENAI_API_KEY")
    ap.add_argument("--out", type=Path, default=None)
    a = ap.parse_args(argv)
    emb = make_embedder(a)
    margin_source = "--margin-m (embedder not stated)" if a.margin_m is not None else "none"
    if a.margin_file is not None:
        if a.margin_m is not None:
            raise SystemExit("give --margin-m or --margin-file, not both")
        a.margin_m, margin_source = margin_from_file(a.margin_file, emb.served_model)
    rule = S2Rule(alpha=a.alpha)
    judge_llm = None
    if a.judge_equal_model:
        from omega_collapse.eval.judge_runs import openai_compatible_llm, same_family_as_agents
        if same_family_as_agents(a.judge_equal_model):
            raise SystemExit(f"judge {a.judge_equal_model!r} is OpenAI family, like the agents")
        if not a.write_equalized:
            raise SystemExit("--judge-equal-model needs --write-equalized (the judge log and judge.json files go there)")
        a.write_equalized.mkdir(parents=True, exist_ok=True)
        judge_llm = openai_compatible_llm(a.judge_base_url, a.judge_equal_model, a.judge_key_env,
                                          a.write_equalized / "judge_log.jsonl")
    res = evaluate(a.results, emb, a.judge_dir, a.margin_m, rule, equal_utterance=not a.no_equal_utterance,
                   judge_llm=judge_llm, judge_equal_dir=a.judge_equal_dir, write_equalized_to=a.write_equalized)
    res["embedding"] = {"served_model": emb.served_model, "api_calls": emb.api_calls, "cache_hits": emb.hits}
    res["margin_source"] = margin_source
    txt = f"evaluation embedder: {emb.served_model}; m from {margin_source}\n" + report(res)
    print(txt, end="")
    if a.out:
        a.out.write_text(json.dumps(res, indent=1, default=float))
        a.out.with_suffix(".txt").write_text(txt)
    return 0 if res["full"]["tier"] in ("Full", "Partial", "Null") else 3


if __name__ == "__main__":
    raise SystemExit(main())
