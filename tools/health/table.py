"""Mechanism-health table for D2 development rounds (PROPOSAL.md s4.3; order t-2026-12-17-omega-collapse-health-table).

    python -m tools.health.table <run folder> [--b <arm-B run folder> ...] [--json <out.json>]

The JSON goes to --json, else next to the run folder as <run folder>.health_table.json (never inside it: the run
folder holds only what the run wrote). Prints the six rows of the table with value, threshold and PASS / FAIL / MISSING / UNDECIDED, then the per-kind
sample counts (v2 status), and writes the same as JSON. Reads only the run logs, through tools/health/reader.py (the
only module that knows field names). No LLM call, no network.

The table (PROPOSAL.md s4.3, verbatim) and how each row is computed here. Every threshold is the table's; the
readings the table leaves open are marked "choice" and are constants or docstrings below.

| Test | Pass |
|---|---|
| Each sensor fires on baseline transcripts | 20-80% of turns |
| No need pegged above 0.9 or below 0.1 | never for more than 30 rounds |
| Move-kind entropy in rounds 101-200 | at least 1.5 of 2.58 bits |
| Largest share of moves on one target | at most 10% |
| Predicted against realised need reduction | positive correlation |
| Off-topic rate on the Coherence sensor | not above arm B's |

1 sensors_fire: on the arm-B runs (--b), the share of sensor readings with fired[need] true, per need (sensor),
  pooled over the B runs. PASS iff every one of the four sensors has 0.20 <= share <= 0.80 (ends inclusive: choice).
  Choice: a reading is one sensor call, i.e. one (utterance, observing agent); when a sensor reads each utterance
  once the two coincide.
2 no_pegged_need: per agent stream and need, the level of a round is the last reading in that round, carried
  forward through rounds without a reading (choice: the core holds the last level). A round is pegged when that
  level is > 0.9 or < 0.1 (strict). FAIL iff some stream has more than 30 consecutive rounds pegged on the same side;
  30 passes, 31 fails. Every agent that has readings must have levels for all four needs; an (agent, need) stream
  that is absent gives MISSING (never a pass), even when another agent logged that need.
3 kind_entropy: Shannon entropy (bits) of the kinds of the moves made in rounds 101-200 (inclusive, all agents
  pooled). PASS iff >= 1.5. The maximum over six kinds is log2(6) = 2.585 (the table's 2.58). MISSING when the logs
  do not reach round 200 (choice: a partial window never passes).
4 target_share: over the whole run (choice), among moves with at least one agenda target (far_recall has none and is
  left out of the denominator: choice), the largest share of moves that include one target (a connect_clusters move
  counts for both its targets). PASS iff <= 0.10.
5 prediction_correlation: Pearson r between predicted and realised need reduction over every v2 sample of every
  agent (one per attempt and need; predicted = -expected, realised = -change). PASS iff r > 0 (r = 0 fails).
  UNDECIDED with fewer than 3 pairs or a constant side.
6 off_topic_vs_b: share of the run's Coherence readings with off_topic true against the same share pooled over the
  B runs. PASS iff run <= B (equal passes: "not above").

A row PASSes only on values computed from logged fields. A field that is absent gives MISSING with the field named
(reader.FIELDS); it is never defaulted and never counts as a pass. The table passes only when all six rows PASS.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
from collections import Counter
from typing import Dict, List, Optional, Sequence

if __package__ in (None, ""):                       # python tools/health/table.py
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from tools.health import reader as R

PASS, FAIL, MISSING, UNDECIDED = "PASS", "FAIL", "MISSING", "UNDECIDED"

# Thresholds, exactly PROPOSAL.md s4.3.
FIRE_MIN, FIRE_MAX = 0.20, 0.80
PEG_HIGH, PEG_LOW = 0.9, 0.1
PEG_MAX_ROUNDS = 30
ENTROPY_ROUNDS = (101, 200)
ENTROPY_MIN = 1.5
ENTROPY_MAX = math.log2(len(R.KINDS))          # 2.585 bits, six kinds
TARGET_SHARE_MAX = 0.10
MIN_PAIRS = 3

ROW_TESTS = [
    ("sensors_fire", "Each sensor fires on baseline transcripts", "20-80% of turns"),
    ("no_pegged_need", "No need pegged above 0.9 or below 0.1", "never for more than 30 rounds"),
    ("kind_entropy", "Move-kind entropy in rounds 101-200", "at least 1.5 of 2.58 bits"),
    ("target_share", "Largest share of moves on one target", "at most 10%"),
    ("prediction_correlation", "Predicted against realised need reduction", "positive correlation"),
    ("off_topic_vs_b", "Off-topic rate on the Coherence sensor", "not above arm B's"),
]
_TEST = {k: (t, th) for k, t, th in ROW_TESTS}


def _row(rid, status, value=None, detail="", needs=()):
    test, threshold = _TEST[rid]
    if status == PASS and needs:
        raise AssertionError("a row with missing inputs cannot pass")
    return {"id": rid, "test": test, "threshold": threshold, "status": status, "value": value, "detail": detail,
            "needs": list(needs)}


def _combine(statuses):
    if FAIL in statuses:
        return FAIL
    if MISSING in statuses:
        return MISSING
    if UNDECIDED in statuses:
        return UNDECIDED
    return PASS


# ----------------------------------------------------------------------------------------------- the six rows
def row_sensors_fire(b_readings: Optional[List[R.Reading]]) -> dict:
    """b_readings: the arm-B runs' sensor readings pooled (None: no B run given or none logged readings)."""
    if b_readings is None:
        return _row("sensors_fire", MISSING, detail="no arm-B sensor readings", needs=[R.FIELDS["b_sensor_fired"]])
    per, sts, missing = {}, [], []
    for n in R.NEEDS:
        flags = [x.fired[n] for x in b_readings if n in x.fired]
        if not flags:
            per[n] = {"share": None, "n": 0}
            sts.append(MISSING)
            missing.append(n)
            continue
        s = sum(flags) / len(flags)
        ok = FIRE_MIN <= s <= FIRE_MAX
        per[n] = {"share": s, "n": len(flags), "pass": ok}
        sts.append(PASS if ok else FAIL)
    st = _combine(sts)
    detail = "; ".join(f"{n} {v['share']:.3f} (n={v['n']})" if v["share"] is not None else f"{n} not logged"
                       for n, v in per.items())
    needs = [R.FIELDS["b_sensor_fired"] + " (absent for: " + ", ".join(missing) + ")"] if missing else []
    return _row("sensors_fire", st, per, detail, needs)


def _streams(readings, key):
    """{(agent, need): {round: level}} with the last reading of each round."""
    out = {}
    for x in sorted(readings, key=lambda x: (x.round, x.turn if isinstance(x.turn, int) else -1)):
        for n, v in getattr(x, key).items():
            out.setdefault((x.agent, n), {})[x.round] = v
    return out


def longest_pegged(levels_by_round: Dict[int, float]):
    """(longest run of consecutive rounds pegged on one side, side, first round) for one stream. Rounds without a
    reading carry the previous level forward."""
    best, side_best, start_best = 0, None, None
    cur, side, start, level = 0, None, None, None
    for rnd in range(min(levels_by_round), max(levels_by_round) + 1):
        level = levels_by_round.get(rnd, level)
        s = "above 0.9" if level > PEG_HIGH else ("below 0.1" if level < PEG_LOW else None)
        if s is not None and s == side:
            cur += 1
        elif s is not None:
            cur, side, start = 1, s, rnd
        else:
            cur, side, start = 0, None, None
        if cur > best:
            best, side_best, start_best = cur, side, start
    return best, side_best, start_best


def row_no_pegged_need(readings: Optional[List[R.Reading]]) -> dict:
    if readings is None:
        return _row("no_pegged_need", MISSING, detail="no sensor readings in the run", needs=[R.FIELDS["sensor_levels"]])
    st = _streams(readings, "levels")
    agents = sorted({x.agent for x in readings}, key=str)
    missing = [f"{a}/{n}" for a in agents for n in R.NEEDS if (a, n) not in st]
    if not agents:
        missing = list(R.NEEDS)
    worst = {"rounds": 0, "agent": None, "need": None, "side": None, "from_round": None}
    per = {}
    for (agent, n), lv in sorted(st.items(), key=lambda kv: (str(kv[0][0]), kv[0][1])):
        k, side, start = longest_pegged(lv)
        per[f"{agent}/{n}"] = k
        if k > worst["rounds"]:
            worst = {"rounds": k, "agent": agent, "need": n, "side": side, "from_round": start}
    fail = worst["rounds"] > PEG_MAX_ROUNDS
    status = FAIL if fail else (MISSING if missing else PASS)
    detail = (f"longest pegged run {worst['rounds']} rounds" +
              (f" ({worst['agent']}/{worst['need']} {worst['side']} from round {worst['from_round']})"
               if worst["rounds"] else "") + (f"; no levels for {', '.join(missing)}" if missing else ""))
    needs = [R.FIELDS["sensor_levels"] + " (absent for: " + ", ".join(missing) + ")"] if missing else []
    return _row("no_pegged_need", status, {"longest": worst, "per_stream": per}, detail, needs)


def entropy_bits(counts) -> float:
    tot = sum(counts)
    return -sum(c / tot * math.log2(c / tot) for c in counts if c) if tot else 0.0


def row_kind_entropy(moves: Optional[List[R.Move]], last_round: Optional[int]) -> dict:
    lo, hi = ENTROPY_ROUNDS
    if moves is None:
        return _row("kind_entropy", MISSING, detail="no controller log", needs=[R.FIELDS["moves"]])
    whole = Counter(m.kind for m in moves)
    diag = {"whole_run_bits": round(entropy_bits(whole.values()), 4), "whole_run_counts": dict(whole),
            "last_round": last_round}
    if last_round is None or last_round < hi:
        return _row("kind_entropy", MISSING, diag,
                    f"logs end at round {last_round}; the row needs rounds {lo}-{hi} "
                    f"(diagnostic only, never a pass: whole-run entropy {diag['whole_run_bits']:.3f} bits)",
                    needs=[f'{R.FIELDS["moves"]} for rounds {lo}-{hi} (a run of at least {hi} rounds)'])
    win = Counter(m.kind for m in moves if lo <= m.round <= hi)
    if not win:
        return _row("kind_entropy", UNDECIDED, diag, f"no moves in rounds {lo}-{hi}")
    h = entropy_bits(win.values())
    v = {"bits": h, "max_bits": ENTROPY_MAX, "counts": dict(win), "n": sum(win.values()), **diag}
    return _row("kind_entropy", PASS if h >= ENTROPY_MIN else FAIL, v,
                f"{h:.3f} of {ENTROPY_MAX:.3f} bits over {v['n']} moves")


def row_target_share(moves: Optional[List[R.Move]]) -> dict:
    if moves is None:
        return _row("target_share", MISSING, detail="no controller log", needs=[R.FIELDS["moves"]])
    targeted = [m for m in moves if m.targets]
    if not targeted:
        return _row("target_share", UNDECIDED, None, "no move with an agenda target")
    c = Counter(t for m in targeted for t in set(m.targets))
    top, k = max(sorted(c.items()), key=lambda kv: kv[1])
    s = k / len(targeted)
    v = {"share": s, "target": top, "moves_on_target": k, "targeted_moves": len(targeted),
         "untargeted_moves": len(moves) - len(targeted), "top5": c.most_common(5)}
    return _row("target_share", PASS if s <= TARGET_SHARE_MAX else FAIL, v,
                f"{top}: {k} of {len(targeted)} targeted moves = {s:.3f}")


def pearson(xs: Sequence[float], ys: Sequence[float]) -> Optional[float]:
    n = len(xs)
    if n < 2:
        return None
    mx, my = sum(xs) / n, sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    syy = sum((y - my) ** 2 for y in ys)
    if sxx == 0 or syy == 0:
        return None
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / math.sqrt(sxx * syy)


def row_prediction_correlation(pairs: Optional[List[dict]]) -> dict:
    if pairs is None:
        return _row("prediction_correlation", MISSING, detail="no v2 status snapshot with samples",
                    needs=[R.FIELDS["v2_samples"]])
    xs = [p["predicted"] for p in pairs]
    ys = [p["realised"] for p in pairs]
    r = pearson(xs, ys) if len(pairs) >= MIN_PAIRS else None
    if r is None:
        return _row("prediction_correlation", UNDECIDED, {"r": None, "n": len(pairs)},
                    f"{len(pairs)} pairs (need >= {MIN_PAIRS} with both sides varying)")
    return _row("prediction_correlation", PASS if r > 0 else FAIL, {"r": r, "n": len(pairs)},
                f"Pearson r = {r:.4f} over {len(pairs)} (attempt, need) samples")


def _off_rate(readings):
    flags = [x.off_topic for x in readings or [] if x.off_topic is not None]
    return (sum(flags) / len(flags), len(flags)) if flags else (None, 0)


def row_off_topic_vs_b(readings: Optional[List[R.Reading]], b_readings: Optional[List[R.Reading]]) -> dict:
    d, nd = _off_rate(readings)
    b, nb = _off_rate(b_readings)
    needs = []
    if d is None:
        needs.append(R.FIELDS["sensor_off_topic"])
    if b is None:
        needs.append(R.FIELDS["b_sensor_off_topic"])
    v = {"run": d, "n_run": nd, "b": b, "n_b": nb}
    if needs:
        return _row("off_topic_vs_b", MISSING, v, "run " + ("not logged" if d is None else f"{d:.3f}") +
                    ", arm B " + ("not logged" if b is None else f"{b:.3f}"), needs)
    return _row("off_topic_vs_b", PASS if d <= b else FAIL, v, f"run {d:.3f} (n={nd}) vs arm B {b:.3f} (n={nb})")


# ----------------------------------------------------------------------------------------------- whole table
def _pooled_b(b_runs):
    pooled, any_ = [], False
    for b in b_runs:
        rs = R.sensor_readings(b)
        if rs is not None:
            any_ = True
            pooled += rs
    return pooled if any_ else None


def build_table(run_dir, b_dirs=()) -> dict:
    run = R.load_run(run_dir)
    bs = [R.load_run(b) for b in b_dirs]
    readings = R.sensor_readings(run)
    b_read = _pooled_b(bs)
    mv = R.moves(run)
    rows = [
        row_sensors_fire(b_read),
        row_no_pegged_need(readings),
        row_kind_entropy(mv, R.last_round(run)),
        row_target_share(mv),
        row_prediction_correlation(R.prediction_pairs(run)),
        row_off_topic_vs_b(readings, b_read),
    ]
    sc = R.sample_counts(run)
    thr = R.thresholds_ref(run)
    b_thr = {os.path.basename(os.path.abspath(b.path)): R.thresholds_ref(b) for b in bs}
    pooled = None
    if sc is not None:
        pooled = {}
        for d in sc.values():
            for k, nd in d.items():
                for n, c in nd.items():
                    pooled.setdefault(k, {}).setdefault(n, 0)
                    pooled[k][n] += c
    missing = []
    for r in rows:
        for f in r["needs"]:
            if f not in missing:
                missing.append(f)
    if sc is None:
        missing.append(R.FIELDS["sample_counts"])
    if readings is not None and thr is None:
        missing.append(R.FIELDS["thresholds"] + " (run)")
    if b_read is not None and any(v is None for v in b_thr.values()):
        missing.append(R.FIELDS["thresholds"] + " (B runs: " + ", ".join(k for k, v in b_thr.items() if v is None) + ")")
    shas = {v["sha256"] for v in list(b_thr.values()) + [thr] if v}
    return {
        "run": str(run_dir), "arm": R.arm(run), "topic": R.meta_value(run, "topic"),
        "seed": R.meta_value(run, "seed"), "last_round": R.last_round(run), "total_rounds": R.total_rounds(run),
        "thresholds": thr, "b_thresholds": b_thr, "same_thresholds": len(shas) <= 1,
        "b_runs": [str(b) for b in b_dirs], "sources": run.sources,
        "b_sources": {os.path.basename(os.path.abspath(b.path)): b.sources for b in bs},
        "rows": rows, "all_pass": all(r["status"] == PASS for r in rows),
        "sample_counts": {"source": R.sample_counts_source(run), "per_agent": sc, "pooled": pooled},
        "missing_fields": missing,
    }


def _fmt_value(r):
    v = r["value"]
    rid = r["id"]
    if v is None:
        return "-"
    if rid == "sensors_fire":
        return ", ".join(f"{n} {d['share']:.2f}" if d["share"] is not None else f"{n} -" for n, d in v.items())
    if rid == "no_pegged_need":
        return f"{v['longest']['rounds']} rounds"
    if rid == "kind_entropy":
        return f"{v['bits']:.3f} bits" if "bits" in v else "-"
    if rid == "target_share":
        return f"{v['share']:.3f} ({v['target']})"
    if rid == "prediction_correlation":
        return "-" if v["r"] is None else f"r={v['r']:.3f}"
    if rid == "off_topic_vs_b":
        f = lambda x: "-" if x is None else f"{x:.3f}"
        return f"{f(v['run'])} vs B {f(v['b'])}"
    return str(v)


def report(t: dict) -> str:
    L = [f"Mechanism-health table (PROPOSAL.md s4.3) for {t['run']}",
         f"arm {t['arm']}, topic {t['topic']!r}, seed {t['seed']}, logs to round {t['last_round']} "
         f"(total_rounds {t['total_rounds']}); B runs: {len(t['b_runs'])}",
         f"sources: {json.dumps(t['sources'])}",
         "sensor thresholds: run " + (f"{t['thresholds']['path']} sha256 {t['thresholds']['sha256']}"
                                      if t.get("thresholds") else "not named") +
         "; B " + (", ".join(f"{k} {v['sha256'][:12]}" if v else f"{k} not named"
                             for k, v in (t.get("b_thresholds") or {}).items()) or "none") +
         ("" if t.get("same_thresholds", True) else "  WARNING: run and B use different thresholds files"), ""]
    w = max(len(r["test"]) for r in t["rows"])
    L.append(f"{'#':<2} {'Test':<{w}}  {'Pass':<30}  {'Value':<34}  Result")
    for i, r in enumerate(t["rows"], 1):
        L.append(f"{i:<2} {r['test']:<{w}}  {r['threshold']:<30}  {_fmt_value(r):<34}  {r['status']}")
    L.append("")
    for i, r in enumerate(t["rows"], 1):
        L.append(f"{i}. {r['status']}: {r['detail']}")
        for f in r["needs"]:
            L.append(f"   needs: {f}")
    L.append("")
    L.append("TABLE: " + ("PASS (all six rows pass)" if t["all_pass"] else
                          "NOT PASSED (" + ", ".join(f"{c} {s}" for s, c in
                                                     Counter(r['status'] for r in t['rows']).items()) + ")"))
    L.append("")
    sc = t["sample_counts"]
    if sc["per_agent"] is None:
        L.append("Per-kind sample counts: MISSING (needs: " + R.FIELDS["sample_counts"] + ")")
    else:
        L.append(f"Per-kind sample counts (v2 status, via {sc['source']}): samples per (kind, need)")
        kinds = sorted(sc["pooled"], key=lambda k: (R.KINDS.index(k) if k in R.KINDS else 99, k))
        needs = list(R.NEEDS) + sorted({n for d in sc["pooled"].values() for n in d} - set(R.NEEDS))
        agents = sorted(sc["per_agent"])
        L.append(f"  {'kind':<18} " + " ".join(f"{n:>9}" for n in needs) + "   " +
                 " ".join(f"{a:>8}" for a in agents) + "  (per agent: max over needs)")
        for k in kinds:
            L.append(f"  {k:<18} " + " ".join(f"{sc['pooled'][k].get(n, 0):>9}" for n in needs) + "   " +
                     " ".join(f"{max(sc['per_agent'][a].get(k, {}).values(), default=0):>8}" for a in agents))
    if t["missing_fields"]:
        L.append("")
        L.append("Fields the logs lack (what D2 must log):")
        for f in t["missing_fields"]:
            L.append(f"  - {f}")
    return "\n".join(L)


def default_json_path(run_dir) -> str:
    """<parent>/<run folder name>.health_table.json: outside the run folder (the run's own files stay untouched)."""
    p = os.path.abspath(run_dir).rstrip(os.sep)
    return os.path.join(os.path.dirname(p), os.path.basename(p) + ".health_table.json")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Mechanism-health table (PROPOSAL.md s4.3) from run logs.")
    ap.add_argument("run", help="D2 or R run folder (controller_log.jsonl, omega_run.json, ...)")
    ap.add_argument("--b", nargs="*", default=[], help="arm-B comparison run folders (rows 1 and 6)")
    ap.add_argument("--json", help="write the table as JSON here (default: <run folder>.health_table.json, next to "
                                   "the run folder, never inside it)")
    a = ap.parse_args(argv)
    t = build_table(a.run, a.b)
    out = a.json or default_json_path(a.run)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(t, fh, indent=1, sort_keys=False)
        fh.write("\n")
    print(report(t))
    print(f"\nJSON: {out}")
    return 0 if t["all_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
