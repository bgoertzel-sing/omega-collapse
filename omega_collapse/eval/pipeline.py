"""Score pilot runs and apply the GO rule.

Input layout (docs/INTERFACES.md s1): <runs_dir>/<run_id>/transcript.jsonl,
plus <run_id>/gate.json written by the harness (S0 sanity gate):
    {"seed": int, "zero_embeddings": int, "records_written": int, "records_indexed": int}
and, after judging, <run_id>/judge.json: {"quality": float, "ideas": float}.
A run without gate.json counts as a FAILED gate (never assumed OK).

Per run (metrics.json):
- within-run (paper code, semantic.py) on the transcript rendered to the
  paper's log format; late window = rounds 101-200 (windows 11-20):
  within_late_first (1 - sim to interval 1), within_late_reanchored
  (1 - sim to interval 2), divergence_late, late_slope_per100;
- Vendi (vendi.py) per window on utterance embeddings, late mean;
- lexical (lexical.py): plateau flag, late 4-gram repetition rate.
Per arm: cross-run diversity = 1 - mean over late windows of the paper's
weighted mean pairwise cosine between the arm's replicate runs.
Vendi RNG: one default_rng(seed) per run (not one stream across a cohort
as in the paper) so a run's score does not depend on which other runs
are scored; numbers per draw are otherwise identical.

CLI:  python3 -m omega_collapse.eval.pipeline --runs-dir runs --cache-dir cache/emb --out metrics.json
      [--fake-embed]  (offline deterministic embeddings; canary/tests only)
Real embeddings need OPENAI_API_KEY (text-embedding-3-large).
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Dict, List, Sequence

import numpy as np

from ..metrics import lexical, semantic, vendi, unigram
from ..metrics.embed import CachedEmbeddings, embed_utterances
from ..metrics.utterances import Utterance, read_transcript_jsonl
from .go_rule import A0Curve, RunSummary, Thresholds, decide

LATE = (101, 200)


def render_paper_log(utts: Sequence[Utterance], rounds: Sequence[int]) -> str:
    """jsonl utterances -> the paper simulator's print format, which both
    semantic parsers read: '===== Round r order: [...] =====' then
    "[Round r] (MAIN) Name said: 'text'" per utterance."""
    by: Dict[int, List[Utterance]] = {}
    for u in utts:
        by.setdefault(u.round_id, []).append(u)
    lines = []
    for r in rounds:
        us = by.get(r, [])
        order = list(dict.fromkeys(u.speaker for u in us))
        lines.append(f"===== Round {r} order: {order!r} =====")
        for u in us:
            lines.append(f"[Round {r}] (MAIN) {u.speaker} said: '{u.text}'")
    return "\n".join(lines) + "\n"


def _late_slope_per100(rows: List[dict], values: Sequence[float], lo: int, hi: int) -> float:
    xs, ys = [], []
    for r, v in zip(rows, values):
        if r["round_start"] >= lo and r["round_end"] <= hi and not math.isnan(v):
            xs.append((r["round_start"] + r["round_end"]) / 2.0)
            ys.append(float(v))
    if len(xs) < 3:
        return float("nan")
    return float(np.polyfit(xs, ys, 1)[0] * 100.0)


def gate_ok(run_dir: Path) -> tuple:
    p = run_dir / "gate.json"
    if not p.exists():
        return False, "no gate.json"
    from omega_collapse.gate import GateRefused, check_fields
    try:
        g = check_fields(json.loads(p.read_text()))
    except (OSError, UnicodeDecodeError, ValueError, AttributeError, GateRefused) as e:
        # unreadable file or a missing/non-integer field: a failed gate, never a passing default
        return False, f"gate.json unreadable: {e}"
    if g["zero_embeddings"] != 0:
        return False, f"zero_embeddings={g['zero_embeddings']}"
    if g["records_indexed"] < g["records_written"]:
        return False, f"indexed {g['records_indexed']} < written {g['records_written']}"
    # optional run-status keys added by the S1 drivers (omega_harness/runmeta.annotate_gate); the harness
    # counts above are never rewritten, so a failed or short run is refused here instead.
    raw = json.loads(p.read_text())
    if "status" in raw and raw["status"] != "ok":
        return False, f"run status={raw['status']}"
    if raw.get("driver_embedding_failure"):
        return False, "driver saw an embedding failure"
    rd, rt = raw.get("rounds_done"), raw.get("rounds_target")
    if rt is not None and (not isinstance(rd, int) or not isinstance(rt, int) or rd < rt):
        return False, f"short run: rounds_done {rd} < rounds_target {rt}"
    return True, "ok"


MAX_SHORT_WINDOWS = 2  # of the 10 late windows; Vendi then rests on >= 8 windows


class RunUnscorable(ValueError):
    """A run that cannot be scored; reported per run, never crashes the command."""


def score_run(run_dir: Path, embedder, window_rounds: int = 10) -> Dict[str, object]:
    utts, rounds = read_transcript_jsonl(run_dir / "transcript.jsonl")
    if not utts:
        raise ValueError(f"{run_dir}: empty transcript")
    if rounds != list(range(1, rounds[-1] + 1)):
        raise ValueError(f"{run_dir}: rounds not contiguous from 1")
    if rounds[-1] < LATE[1]:
        raise ValueError(f"{run_dir}: {rounds[-1]} rounds < {LATE[1]} (late window incomplete)")
    arms = {u.tag for u in utts}
    if len(arms) != 1:
        raise ValueError(f"{run_dir}: mixed arms {arms}")
    log = render_paper_log(utts, rounds)
    w = semantic.within_run(log, embedder, run_dir.name)
    rows = w["rows"]
    first = [1.0 - r["sim_vs_first"] for r in rows]
    re2 = semantic.reanchored(w["vectors"], 2).tolist()
    div = semantic.divergence(rows)
    E = embed_utterances(embedder, [u.text for u in utts])
    wins = [(u.round_id - 1) // window_rounds + 1 for u in utts]
    late_w = list(range((LATE[0] - 1) // window_rounds + 1, LATE[1] // window_rounds + 1))
    # Review 1: with 3 speakers x 10 rounds a window holds exactly m = 30
    # utterances, so one empty/dropped turn made vendi_by_interval raise and
    # aborted the whole command. Refuse-never-pad is kept per window: a short
    # window is left out of the Vendi mean and listed; the run fails (with a
    # reason, not a crash) only if more than MAX_SHORT_WINDOWS are short.
    short = [w_ for w_ in late_w if sum(1 for x in wins if x == w_) < vendi.RAREFACTION_M]
    ok_w = [w_ for w_ in late_w if w_ not in short]
    vrows = vendi.vendi_by_interval([(run_dir.name, wins, E)], windows=ok_w) if ok_w else []
    if len(short) > MAX_SHORT_WINDOWS:
        raise RunUnscorable(f"{run_dir.name}: late windows {short} have fewer than "
                            f"{vendi.RAREFACTION_M} utterances "
                            f"(> {MAX_SHORT_WINDOWS} short windows; Vendi refuses to pad)")
    tb = lexical.tokens_by_window([(u.round_id, u.text) for u in utts], window_rounds)
    _, cum = lexical.cumulative_types(tb)
    rep = lexical.ngram_repetition_rate(tb)
    ok, why = gate_ok(run_dir)
    try:
        seed = json.loads((run_dir / "gate.json").read_text()).get("seed")
    except (OSError, ValueError, AttributeError):
        seed = None
    if seed is None:  # gate.json missing: the run fails the gate, but keep it identifiable
        import re
        m = re.search(r"_s(\d+)$", run_dir.name)
        seed = int(m.group(1)) if m else None
    jq = None
    if (run_dir / "judge.json").exists():
        jq = float(json.loads((run_dir / "judge.json").read_text())["quality"])
    return {
        "run_id": run_dir.name, "arm": arms.pop(), "seed": seed, "n_utterances": len(utts), "n_rounds": rounds[-1],
        "within_late_first": semantic.late_window(rows, first, *LATE),
        "within_late_reanchored": semantic.late_window(rows, re2, *LATE),
        "divergence_late": semantic.late_window(rows, div, *LATE),
        "late_slope_per100": _late_slope_per100(rows, first, *LATE),
        "vendi_late": float(np.mean([r["mean_norm_vendi"] for r in vrows])),
        "vendi_short_windows": short,
        "vendi_qc_ok": all(r["h_range_ok"] and r["s_eff_range_ok"] and r["norm_vendi_range_ok"] for r in vrows),
        "lexical": lexical.lexical_plateau(cum),
        "unigram_reference": unigram.unigram_reference(tb, run_dir.name)[1],
        "ngram4_repetition_late": float(np.nanmean([rep[k] for k in late_w if k in rep])),
        "gate_ok": ok, "gate_reason": why, "judge_quality": jq,
        "_log": log,
        # Amendment 2026-12-14: per-interval curve (incl. interval 1) for the revised A0 gate
        "_a0_rows": [(int(r["round_start"]), int(r["round_end"]), float(v)) for r, v in zip(rows, first)],
    }


def cross_by_arm(scored: Sequence[Dict[str, object]], embedder) -> Dict[str, float]:
    out: Dict[str, float] = {}
    for arm in sorted({str(s["arm"]) for s in scored}):
        logs = {f"{s['run_id']}.txt": str(s["_log"]) for s in scored if s["arm"] == arm}
        if len(logs) < 2:
            continue
        x = semantic.cross_run(logs, embedder)
        span = {int(wid): (s0, e0) for (wid, s0, e0) in x["windows"]}
        late = [1.0 - r["weighted_mean"] for r in x["weighted_mean"]
                if span[int(r["window_id"])][0] >= LATE[0] and span[int(r["window_id"])][1] <= LATE[1]
                and not math.isnan(r["weighted_mean"])]
        out[arm] = float(np.mean(late)) if late else float("nan")
    return out


def a0_curves(scored: Sequence[Dict[str, object]]) -> List[A0Curve]:
    """Amendment 2026-12-14 (docs/PREREG.md): A0 curves for the revised A0 gate, so the standard
    evaluation applies it and reports both gates. Raises if an A0 run lacks a seed or curve."""
    out = []
    for s in scored:
        if str(s["arm"]) != "A0":
            continue
        if s["seed"] is None or not s.get("_a0_rows"):
            raise ValueError(f"{s['run_id']}: A0 run without seed or curve; revised A0 gate cannot be computed")
        out.append(A0Curve(int(s["seed"]), list(s["_a0_rows"])))
    return out


def to_summaries(scored: Sequence[Dict[str, object]]) -> List[RunSummary]:
    out = []
    for s in scored:
        if s["seed"] is None:
            raise ValueError(f"{s['run_id']}: seed unknown (gate.json)")
        out.append(RunSummary(str(s["arm"]), int(s["seed"]), float(s["within_late_reanchored"]),
                              float(s["within_late_first"]), float(s["late_slope_per100"]), float(s["vendi_late"]),
                              bool(s["lexical"]["plateau"]), s["judge_quality"],
                              bool(s["gate_ok"]) and bool(s["vendi_qc_ok"])))
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--runs-dir", type=Path, required=True)
    ap.add_argument("--cache-dir", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--fake-embed", action="store_true")
    ap.add_argument("--no-decide", action="store_true", help="score only (e.g. smoke runs)")
    ap.add_argument("--cross-check-model", default="", help="serve embeddings from this model instead of "
                    "text-embedding-3-large (e.g. bge cross-check); needs --dim, uses --base-url/--key-env")
    ap.add_argument("--dim", type=int, default=3072)
    ap.add_argument("--base-url", default="")
    ap.add_argument("--key-env", default="OPENAI_API_KEY")
    a = ap.parse_args(argv)
    if a.fake_embed:
        from ..metrics.fake_embed import FakeEmbeddingsClient
        client = FakeEmbeddingsClient()
    else:
        import os
        from openai import OpenAI
        client = OpenAI(base_url=a.base_url or None, max_retries=8, api_key=os.environ[a.key_env]).embeddings
    emb = CachedEmbeddings(client, a.cache_dir, dim=a.dim, served_model=a.cross_check_model or None)
    runs = sorted(p.parent for p in a.runs_dir.glob("*/transcript.jsonl"))
    if not runs:
        print(f"no runs under {a.runs_dir}", file=sys.stderr)
        return 2
    scored, failed = [], []
    for r in runs:
        try:
            scored.append(score_run(r, emb))
        except ValueError as e:  # structural problems (incl. RunUnscorable): per-run failure with reason
            failed.append({"run_id": r.name, "error": str(e)})
    cross = cross_by_arm(scored, emb)
    res: Dict[str, object] = {"runs": [{k: v for k, v in s.items() if not k.startswith("_")} for s in scored],
                              "failed_runs": failed,
                              "cross_run": cross, "thresholds": Thresholds().__dict__,
                              "embedding": {"api_calls": emb.api_calls, "api_texts": emb.api_texts,
                                            "cache_hits": emb.hits, "est_cost_usd": emb.est_cost_usd(),
                                            "fake": bool(a.fake_embed), "served_model": emb.served_model}}
    if not a.no_decide and failed:
        # The pilot has 2 seeds per arm; a decision without a run would be a
        # different design. Stop and name the runs instead.
        res["decision"] = {"outcome": "STOP_HARNESS", "checks": {"all_runs_scorable": False},
                           "reasons": [f"unscorable run {f['run_id']}: {f['error']}" for f in failed]}
    elif not a.no_decide:
        d = decide(to_summaries(scored), cross, a0_curves=a0_curves(scored) or None)
        res["decision"] = {"outcome": d.outcome, "checks": d.checks, "reasons": d.reasons, "gates": d.gates}
    a.out.write_text(json.dumps(res, indent=1, default=float))
    print(json.dumps(res.get("decision", {"scored": len(scored)})))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
