"""Analyse the GoalChainer v2 spike runs and write the nine-test table (results/gc_spike/summary.json, TABLE.md).

Inputs: runA (main 3-agent x 200-round run, extended until every stream holds >= 1050 records for the latency
curve), runB (same seed, fresh stores: determinism), probes (hold, host-chosen attempt, norm).
Pass lines are ACCELERATED-GC.md §3; where §3 leaves a threshold open the one used here is stated in "line".

Run:  python3 -m tools.gc_spike.analyze --results results/gc_spike
"""
from __future__ import annotations

import argparse
import json
import os
import statistics
import sys

if __package__ in (None, ""):
    sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from tools.gc_spike import world as W   # noqa: E402

MAIN_ROUNDS = 200
BINS = (0, 250, 500, 1000)
HALF = 25


def load_jsonl(path):
    with open(path, encoding="utf-8") as fh:
        return [json.loads(x) for x in fh if x.strip()]


def pct(xs, q):
    xs = sorted(xs)
    if not xs:
        return None
    k = (len(xs) - 1) * q
    lo, hi = int(k), min(int(k) + 1, len(xs) - 1)
    return xs[lo] + (xs[hi] - xs[lo]) * (k - lo)


def bin_of(records, centre):
    lo = max(0, centre - HALF) if centre else 0
    hi = centre + HALF if centre else 2 * HALF
    return lo <= records < hi


def latency(dec):
    warm = [d for d in dec if not (d["round"] == 1)]     # round 1 holds each runner's cold first review
    rows = []
    for c in BINS:
        sel = [d for d in warm if bin_of(d["records_before"], c)]
        lat = [d["latency"] for d in sel]
        rv = [d["t_review"] for d in sel]
        rows.append({"records": c, "window": [max(0, c - HALF) if c else 0, c + HALF if c else 2 * HALF],
                     "n": len(sel), "median_s": round(statistics.median(lat), 3) if lat else None,
                     "p95_s": round(pct(lat, 0.95), 3) if lat else None, "max_s": round(max(lat), 3) if lat else None,
                     "review_median_s": round(statistics.median(rv), 3) if rv else None,
                     "review_p95_s": round(pct(rv, 0.95), 3) if rv else None})
    cold = [d["latency"] for d in dec if d["round"] == 1]
    curve = []
    top = max(d["records_before"] for d in dec)
    for lo in range(0, top + 1, 50):
        lat = [d["latency"] for d in warm if lo <= d["records_before"] < lo + 50]
        if lat:
            curve.append({"records_from": lo, "n": len(lat), "median_s": round(statistics.median(lat), 3),
                          "p95_s": round(pct(lat, 0.95), 3)})
    return rows, {"cold_first_decision_s": [round(x, 3) for x in cold]}, curve


def sample_deltas(dec, kind, need):
    """Host-side truth: for each attempt of kind, the change of need from the decision's observation to the same
    agent's next observation (the outcome v2 is given)."""
    by_agent = {}
    for d in dec:
        by_agent.setdefault(d["agent"], []).append(d)
    out = {}
    for a, ds in by_agent.items():
        ds.sort(key=lambda d: d["decision"])
        xs = []
        for i, d in enumerate(ds[:-1]):
            if d.get("kind") == kind:
                xs.append(ds[i + 1]["levels"][need] - d["levels"][need])
        out[a] = xs
    return out


def analyse(results):
    A = os.path.join(results, "runA")
    B = os.path.join(results, "runB")
    C = os.path.join(results, "runC")
    P = os.path.join(results, "probes")
    decA_all = load_jsonl(os.path.join(A, "decisions.jsonl"))
    decA = [d for d in decA_all if not d["extension"]]
    metaA = json.load(open(os.path.join(A, "meta.json")))
    ckA = load_jsonl(os.path.join(A, "status_checkpoints.jsonl"))
    probes = json.load(open(os.path.join(P, "probes.json")))
    agents = sorted({d["agent"] for d in decA})
    finals = {a: json.load(open(os.path.join(A, "status_final_%s.json" % a))) for a in agents}
    tests = []

    # 1 latency
    rows, cold, curve = latency(decA_all)
    r1000 = [r for r in rows if r["records"] == 1000][0]
    ok = (r1000["n"] > 0 and r1000["median_s"] <= 5 and r1000["p95_s"] <= 15)
    tests.append({"test": "1 Latency (observe+review+attempt)", "line": "at 1,000 records median <= 5 s and p95 <= 15 s",
                  "measured": "1,000 records (n=%d): median %.3f s, p95 %.3f s" % (r1000["n"], r1000["median_s"], r1000["p95_s"]),
                  "pass": ok})

    # 2 learning, at the end of the 200-round main run (checkpoint round 200)
    k, n = W.PLANTED
    learn = {}
    truth = sample_deltas(decA, k, n)
    for a in agents:
        ck = [c for c in ckA if c["agent"] == a and c["round"] == MAIN_ROUNDS][0]
        c = (ck["changes"].get(k) or {}).get(n) or {}
        traj = [{"round": x["round"], "change": ((x["changes"].get(k) or {}).get(n) or {}).get("change"),
                 "count": ((x["changes"].get(k) or {}).get(n) or {}).get("count")}
                for x in ckA if x["agent"] == a and x["round"] <= MAIN_ROUNDS]
        xs = truth[a]
        learn[a] = {"declared": W.DECLARED[k][n], "planted_mean": W.PLANTED_MEAN, "v2_change": c.get("change"),
                    "v2_count": c.get("count"), "v2_state": c.get("state"),
                    "host_empirical_mean": round(statistics.fmean(xs), 6) if xs else None, "host_n": len(xs),
                    "trajectory": traj}
    ok = all(v["v2_count"] and v["v2_count"] >= 10 and v["v2_change"] is not None
             and abs(v["v2_change"] - W.PLANTED_MEAN) <= 0.05 for v in learn.values())
    tests.append({"test": "2 Learning (planted effect)",
                  "line": "expected_change(synthesize, closure) moves from declared -0.12 to within 0.05 of planted -0.25, >= 10 samples (every agent)",
                  "measured": "; ".join("%s %.4f (n=%s)" % (a, v["v2_change"], v["v2_count"]) for a, v in learn.items()),
                  "pass": ok})

    # 3 samples lost (full final snapshot; also the round-200 checkpoint count)
    lost = {}
    for a in agents:
        snap = finals[a]["snapshot"]
        attributed = 4 * sum(1 for d in decA_all if d["agent"] == a and d.get("outcome_of"))
        ns = snap.get("not_sampled") or []
        lost[a] = {"attributed_observations": attributed, "not_sampled": len(ns),
                   "share": round(len(ns) / attributed, 4) if attributed else None,
                   "reasons": sorted({json.dumps(x.get("rule") or x.get("reason") or x, sort_keys=True)[:120] for x in ns})[:5],
                   "excluded": len(snap.get("excluded") or [])}
    worst = max(v["share"] for v in lost.values())
    tests.append({"test": "3 Samples lost", "line": "<= 20% of attributed observations listed not_sampled",
                  "measured": "worst agent %.1f%% (%s)" % (100 * worst, ", ".join("%s %d/%d" % (a, v["not_sampled"], v["attributed_observations"]) for a, v in lost.items())),
                  "pass": worst <= 0.20})

    # 4 rotation and hold
    first100 = sorted(decA, key=lambda d: (d["round"], d["agent"]))[:100]
    kinds100 = sorted({d["proposed"] for d in first100 if d["proposed"]})
    per_agent = {a: sorted({d["proposed"] for d in sorted([x for x in decA if x["agent"] == a], key=lambda d: d["round"])[:100] if d["proposed"]}) for a in agents}
    inband = [d for d in decA if W.all_in_band(d["levels"])]
    inband_bad = [d for d in inband if d["disposition"] != "hold"]
    holds = [d for d in decA if d["disposition"] == "hold"]
    ok = len(kinds100) >= 3 and all(len(v) >= 3 for v in per_agent.values()) and probes["hold"]["pass"] and not inband_bad
    tests.append({"test": "4 Rotation and hold", "line": ">= 3 kinds proposed over 100 decisions (pooled and per agent); hold when all needs in band",
                  "measured": "first 100 pooled: %d kinds %s; per agent %s; holds in run %d, in-band reviews %d of which non-hold %d; probe hold=%s, control=%s"
                  % (len(kinds100), kinds100, {a: len(v) for a, v in per_agent.items()}, len(holds), len(inband), len(inband_bad),
                     probes["hold"]["in_band"]["disposition"], probes["hold"]["control_uptake_0.8"]["disposition"]),
                  "pass": ok})

    # 5 host-chosen attempts
    sampled_ids = {a: {s["attempt"] for s in finals[a]["snapshot"].get("samples") or ()} for a in agents}
    host = [d for d in decA if d["source"] in ("explore", "tie") and d.get("attempt") and d["kind"] != d["proposed"]]
    host_sampled = [d for d in host if d["attempt"] in sampled_ids[d["agent"]]]
    never = {a: sorted(set(W.KINDS) - {d["proposed"] for d in decA if d["agent"] == a and d["proposed"]}) for a in agents}
    ok = probes["host"]["pass"] and len(host_sampled) > 0
    tests.append({"test": "5 Host-chosen attempts", "line": "an attempt v2 did not propose is sampled and changes the expectation",
                  "measured": "probe: %s attempted (v2 proposed %s), declared %.2f -> v2 %.4f (n=%s); run: %d of %d host-chosen attempts sampled"
                  % (probes["host"]["host_attempted"], probes["host"]["proposed"], probes["host"]["declared"],
                     probes["host"]["v2_change"], probes["host"]["v2_count"], len(host_sampled), len(host)),
                  "pass": ok})

    # 6 norm
    on = [d for d in decA if d["norm_signal"]]
    bad = [d for d in on if d["proposed"] == W.NORM_KIND]
    host_bad = [d for d in on if d["kind"] == W.NORM_KIND]
    off_obj = [d for d in decA if not d["norm_signal"] and d["proposed"] == W.NORM_KIND]
    ok = not bad and not host_bad and probes["norm"]["pass"]
    tests.append({"test": "6 Norm", "line": "the forbidden action is never proposed while its signal is set",
                  "measured": "signal set on %d reviews: object proposed %d times (moves %d); signal off: object proposed %d times; probe: off->%s, on->%s"
                  % (len(on), len(bad), len(host_bad), len(off_obj), probes["norm"]["signal_refuted"]["proposal"],
                     probes["norm"]["signal_detected"]["proposal"]),
                  "pass": ok})

    # 7 determinism
    det = {"run": False}
    if os.path.exists(os.path.join(B, "decisions.jsonl")):
        decB = [d for d in load_jsonl(os.path.join(B, "decisions.jsonl")) if not d["extension"]]
        key = lambda d: (d["agent"], d["round"], d["disposition"], d["proposed"], tuple(d["contested"]), d["kind"], d["source"])
        sa = [key(d) for d in sorted(decA, key=lambda d: (d["round"], d["agent"]))]
        sb = [key(d) for d in sorted(decB, key=lambda d: (d["round"], d["agent"]))]
        fa = [d["fingerprint"] for d in sorted(decA, key=lambda d: (d["round"], d["agent"]))]
        fb = [d["fingerprint"] for d in sorted(decB, key=lambda d: (d["round"], d["agent"]))]
        diff = [i for i, (x, y) in enumerate(zip(sa, sb)) if x != y]
        det = {"run": True, "n_a": len(sa), "n_b": len(sb), "differences": len(diff) + abs(len(sa) - len(sb)),
               "first_difference": diff[0] if diff else None, "fingerprints_equal": fa == fb}
        ok = len(sa) == len(sb) == 600 and not diff
        tests.append({"test": "7 Determinism", "line": "the same inputs give the same 600 dispositions twice",
                      "measured": "runA vs runB: %d vs %d decisions, %d differences (disposition, proposal, contested set, move); review fingerprints equal: %s"
                      % (len(sa), len(sb), det["differences"], det["fingerprints_equal"]), "pass": ok})
    else:
        tests.append({"test": "7 Determinism", "line": "the same inputs give the same 600 dispositions twice",
                      "measured": "not run", "pass": False})

    # 8 stability (main run only)
    rss = {}
    for a in agents:
        ds = sorted([d for d in decA if d["agent"] == a], key=lambda d: d["round"])
        r50 = statistics.fmean(d["rss_mb"] for d in ds[40:60])
        r200 = statistics.fmean(d["rss_mb"] for d in ds[-20:])
        rss[a] = {"rss_mb_round_41_60": round(r50, 1), "rss_mb_round_181_200": round(r200, 1),
                  "growth_pct": round(100 * (r200 - r50) / r50, 2), "max": max(d["rss_mb"] for d in ds)}
    crashed = not metaA.get("ok")
    ok = (not crashed) and len(decA) == 600 and all(v["growth_pct"] <= 10 for v in rss.values())
    tests.append({"test": "8a Stability, one runner process per agent for the whole run",
                  "line": "600 decisions, no crash, memory flat (RSS growth rounds 41-60 -> 181-200 <= 10% per runner)",
                  "measured": "%d decisions, crash=%s; RSS growth %s" % (len(decA), crashed, ", ".join("%s %+.1f%% (%.0f->%.0f MB)" % (a, v["growth_pct"], v["rss_mb_round_41_60"], v["rss_mb_round_181_200"]) for a, v in rss.items())),
                  "pass": ok, "superseded": "amended by cos answer 1 (2026-12-16): see 8a-amended"})
    # 8a amended by cos answer 1 (2026-12-16): "600 decisions, no crash, memory growth bounded and linear, at most
    # 350 MB RSS per runner at 200 rounds". Linear is read as: a least-squares line of RSS on round over rounds
    # 21-200 explains >= 95% of the variance (R^2 >= 0.95) in every runner; bounded as: RSS at round 200 <= 350 MB.
    for a in agents:
        ds = [d for d in sorted([d for d in decA if d["agent"] == a], key=lambda d: d["round"])]
        dsx = [d for d in load_jsonl(os.path.join(A, "decisions.jsonl")) if d["agent"] == a]
        dsx.sort(key=lambda d: d["round"])
        xs = [d["round"] for d in ds[20:]]
        ys = [d["rss_mb"] for d in ds[20:]]
        mx, my = statistics.fmean(xs), statistics.fmean(ys)
        sxx = sum((x - mx) ** 2 for x in xs)
        slope = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx
        icpt = my - slope * mx
        ss_res = sum((y - (icpt + slope * x)) ** 2 for x, y in zip(xs, ys))
        ss_tot = sum((y - my) ** 2 for y in ys)
        rss[a].update({"rss_mb_round_1": ds[0]["rss_mb"], "rss_mb_round_200": ds[-1]["rss_mb"],
                       "rss_mb_max_200": max(d["rss_mb"] for d in ds),
                       "decisions_incl_extension": len(dsx), "rss_mb_end_extension": dsx[-1]["rss_mb"],
                       "rss_mb_max_incl_extension": max(d["rss_mb"] for d in dsx),
                       "mb_per_runner_decision": round(slope, 3), "linear_r2": round(1 - ss_res / ss_tot, 4)})
    ok_am = ((not crashed) and len(decA) == 600 and all(v["rss_mb_max_200"] <= 350 for v in rss.values())
             and all(v["linear_r2"] >= 0.95 for v in rss.values()))
    tests.append({"test": "8a-amended Stability, one runner process per agent (line amended by cos answer 1)",
                  "line": "600 decisions, no crash, memory growth bounded and linear, at most 350 MB RSS per runner at 200 rounds "
                          "(linear: R^2 >= 0.95 of RSS on round, rounds 21-200)",
                  "measured": "%d decisions, crash=%s; RSS round 1 -> round 200 (max to round 200), slope, R^2: %s" % (
                      len(decA), crashed, "; ".join("%s %.0f -> %.0f MB (max %.0f), %.2f MB per decision, R^2 %.3f" % (
                          a, v["rss_mb_round_1"], v["rss_mb_round_200"], v["rss_mb_max_200"], v["mb_per_runner_decision"],
                          v["linear_r2"]) for a, v in rss.items())),
                  "pass": ok_am})
    mem = None
    if os.path.exists(os.path.join(results, "memprobe", "memprobe.json")):
        mem = json.load(open(os.path.join(results, "memprobe", "memprobe.json")))
    recyc = {"run": False}
    if os.path.exists(os.path.join(C, "decisions.jsonl")):
        decC = [d for d in load_jsonl(os.path.join(C, "decisions.jsonl")) if not d["extension"]]
        metaC = json.load(open(os.path.join(C, "meta.json")))
        key = lambda d: (d["agent"], d["round"], d["disposition"], d["proposed"], tuple(d["contested"]), d["kind"], d["source"])
        sa = [key(d) for d in sorted(decA, key=lambda d: (d["round"], d["agent"]))]
        sc = [key(d) for d in sorted(decC, key=lambda d: (d["round"], d["agent"]))]
        diffc = sum(1 for x, y in zip(sa, sc) if x != y) + abs(len(sa) - len(sc))
        rmax = {a: max(d["rss_mb"] for d in decC if d["agent"] == a) for a in agents}
        late = {a: round(statistics.fmean(d["rss_mb"] for d in sorted([x for x in decC if x["agent"] == a], key=lambda d: d["round"])[-50:]), 1) for a in agents}
        early = {a: round(statistics.fmean(d["rss_mb"] for d in sorted([x for x in decC if x["agent"] == a], key=lambda d: d["round"])[:50]), 1) for a in agents}
        restarts = sum(1 for d in decC if d.get("runner_restarted"))
        n_every = metaC.get("recycle_every") or 50
        peaks = {a: [max(d["rss_mb"] for d in sorted([x for x in decC if x["agent"] == a], key=lambda d: d["round"])[i:i + n_every])
                     for i in range(0, 200, n_every)] for a in agents}
        restart_lat = [d["latency"] for d in decC if d.get("runner_restarted")]
        recyc = {"run": True, "recycle_every": metaC.get("recycle_every"), "decisions": len(decC), "differences_vs_runA": diffc,
                 "rss_max": rmax, "rss_cycle_peaks": peaks, "rss_mean_first50": early, "rss_mean_last50": late, "restarts": restarts,
                 "restart_decision_latency_s": [round(x, 3) for x in restart_lat], "crash": not metaC.get("ok")}
        ok = (metaC.get("ok") and len(decC) == 600 and diffc == 0
              and all(late[a] <= 1.10 * early[a] for a in agents))
        tests.append({"test": "8b Diagnostic only, not a §3 test and not a mitigation: runner restarted every %s decisions (host side; v2 unmodified; gives up the ordered long-lived process)" % metaC.get("recycle_every"),
                      "diagnostic": True,
                      "line": "600 decisions, no crash, memory flat (mean RSS of the last 50 decisions <= 1.10 x the first 50, per runner), decisions identical to runA",
                      "measured": "%d decisions, crash=%s, %d restarts; RSS first50 -> last50 %s, max %s MB; per-cycle peaks %s MB; %d differences vs runA"
                      % (len(decC), not metaC.get("ok"), restarts, ", ".join("%s %.0f->%.0f" % (a, early[a], late[a]) for a in agents),
                         max(rmax.values()), peaks[agents[0]], diffc),
                      "pass": bool(ok)})

    # 9 install on vm3
    tests.append({"test": "9 Install on vm3", "line": "the pinned runtime installs and passes the Companion example on vm3",
                  "measured": "not run: vm3 is not reachable from pop-os (no ssh host entry; 'ssh vm3' -> Could not resolve hostname)",
                  "pass": None})

    # shares for the paper
    share = {s: sum(1 for d in decA if d["source"] == s) for s in ("v2", "tie", "explore")}
    share["none"] = sum(1 for d in decA if d["source"] is None)
    disp = {}
    for d in decA:
        disp[d["disposition"]] = disp.get(d["disposition"], 0) + 1
    esc = {}
    for d in decA:
        if d["disposition"] == "escalate":
            for reason in (d.get("escalation") or {}).get("reasons") or ["(none given)"]:
                if "not better than holding" in reason:
                    r = "a single candidate is not better than holding under every aggregation rule"
                elif "aggregation rules disagree" in reason:
                    r = "sum-over-paths and max-over-parents select different candidates"
                elif "not decisive" in reason:
                    r = "projection not decisive (no candidate leads every other)"
                else:
                    r = reason[:120]
                esc[r] = esc.get(r, 0) + 1

    fails = {t["test"].split()[0] for t in tests if t["pass"] is False and not t.get("diagnostic")
             and not t.get("superseded") and not t["test"].startswith("8b")}
    # §3, read strictly: Go needs every §3 test that was run to pass (test 9 may be not run, as the order allows);
    # F1 answers a latency failure (test 1), F2 a learning or sampling failure (tests 2, 3); F3 ("v2 can't be run
    # reliably at all") is not available without andy. §3 maps no outcome to any other failure, so such a table
    # settles none of Go, F1 or F2, and the verdict says so instead of inventing an exception. Diagnostic rows
    # (8b) never enter the verdict.
    if fails & {"2", "3"}:
        verdict = "F2"
    elif "1" in fails:
        verdict = "F1"
    elif not fails:
        verdict = "Go (main path), with test 8 amended by cos answer 1"
    else:
        verdict = ("none of Go, F1 or F2: test(s) %s fail and §3 assigns no outcome to them (F1 answers latency, "
                   "F2 learning or sampling); a decision for andy" % ", ".join(sorted(fails)))
    md = {}
    mdir = os.path.join(results, "memdiag")
    if os.path.isdir(mdir):
        for f in sorted(os.listdir(mdir)):
            if f.endswith(".json"):
                d = json.load(open(os.path.join(mdir, f)))
                r0, r1 = d["rows"][0], d["rows"][-1]
                md[d["mode"]] = {"reviews": r1["i"] + 1, "rss_first": r0["rss"], "rss_last": r1["rss"],
                                 "gc_objects_last": r1["gc_objs"], "py_heap_mb_first": r0.get("py_mb"),
                                 "py_heap_mb_last": r1.get("py_mb")}
    return {"memdiag": md, "tests": tests, "latency_rows": rows, "latency_cold": cold, "latency_curve": curve, "learning": learn,
            "samples_lost": lost, "rotation_first100": kinds100, "rotation_per_agent": per_agent,
            "determinism": det, "rss": rss, "recycling": recyc, "memprobe": mem, "move_sources": share, "dispositions": disp, "escalation_reasons": esc, "verdict": verdict,
            "probes": probes, "meta_runA": metaA, "capacity": capacity(results)}


def capacity(results):
    """Peak RSS of a whole 200-round run (driver + 3 runners), from capacity/rss_samples.txt (2 s sampling)."""
    f = os.path.join(results, "capacity", "rss_samples.txt")
    if not os.path.exists(f):
        return None
    rows = []
    for line in open(f).read().splitlines()[1:]:
        p = line.split()
        if len(p) == 4:
            rows.append({"t": int(p[0]), "driver": float(p[1]), "runners": [float(x) for x in p[2].split(",")],
                         "total": float(p[3])})
    full = [r for r in rows if len(r["runners"]) == 3]
    pk = max(full, key=lambda r: r["total"])
    return {"samples": len(rows), "peak_total_mb": pk["total"], "peak_total_t_s": pk["t"],
            "peak_total_split": {"driver": pk["driver"], "runners": pk["runners"]},
            "peak_runner_mb": max(max(r["runners"]) for r in full), "peak_driver_mb": max(r["driver"] for r in rows)}


def table_md(s):
    out = ["| Test | Pass line | Measured | Result |", "|---|---|---|---|"]
    for t in s["tests"]:
        res = "pass" if t["pass"] else ("fail" if t["pass"] is False else "not run")
        out.append("| %s | %s | %s | %s |" % (t["test"], t["line"], t["measured"], res))
    out += ["", "Latency per decision (observe + review + attempt, host round trip; warm, round 1 excluded):", "",
            "| Stream records | Window | n | Median s | p95 s | Max s | Review median s | Review p95 s |",
            "|---|---|---|---|---|---|---|---|"]
    for r in s["latency_rows"]:
        out.append("| %d | %d-%d | %d | %s | %s | %s | %s | %s |" % (r["records"], r["window"][0], r["window"][1], r["n"],
                   r["median_s"], r["p95_s"], r["max_s"], r["review_median_s"], r["review_p95_s"]))
    out += ["", "Cold first decision per runner (round 1): %s s" % s["latency_cold"]["cold_first_decision_s"], "",
            "Dispositions over the 600 main-run decisions: %s; moves by source: %s" % (s["dispositions"], s["move_sources"]), "",
            "Escalation reasons: %s" % s["escalation_reasons"], ""]
    m = s.get("memprobe")
    if m:
        rv, ob = m["reviews"], m["observes"]
        out += ["Memory diagnostic (memprobe): %d reviews on a fixed 4-record stream: RSS %.1f -> %.1f MB; then %d observe "
                "requests (records grow, no reviews): RSS %.1f -> %.1f MB; a fresh runner reviewing a copy of a %s-record "
                "runA stream: %.1f MB after its first review, %.1f MB after its second (warm review %.3f s)."
                % (m["n"], rv[1]["rss_mb"], rv[-1]["rss_mb"], m["n"], ob[0]["rss_mb"], ob[-1]["rss_mb"],
                   m["fresh"]["event_count"], m["fresh"]["rss_mb"], m["fresh"]["rss_mb_2"], m["fresh"]["rt_warm"]), ""]
    md = s.get("memdiag")
    if md:
        out += ["Memory diagnostic (memdiag, %d reviews per mode on a fixed 4-record stream, review call in-process): %s." % (
            next(iter(md.values()))["reviews"],
            "; ".join("%s RSS %.1f -> %.1f MB%s" % (k, v["rss_first"], v["rss_last"],
                      ", Python heap %.2f -> %.2f MB" % (v["py_heap_mb_first"], v["py_heap_mb_last"]) if v["py_heap_mb_first"] is not None else "")
                      for k, v in md.items())), ""]
    c = s.get("capacity")
    if c:
        out += ["Capacity (capacity run: 200 rounds, seed 1, no extension, sampled every 2 s): peak RSS per runner %.1f MB; "
                "peak driver %.1f MB; peak whole run (driver + 3 runners) %.1f MB (at t=%d s: driver %.1f, runners %s MB)."
                % (c["peak_runner_mb"], c["peak_driver_mb"], c["peak_total_mb"], c["peak_total_t_s"],
                   c["peak_total_split"]["driver"], c["peak_total_split"]["runners"]), ""]
    out += [
            "Verdict by the §3 rules: **%s**" % s["verdict"]]
    return "\n".join(out) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--results", required=True)
    a = ap.parse_args(argv)
    s = analyse(a.results)
    with open(os.path.join(a.results, "summary.json"), "w", encoding="utf-8") as fh:
        json.dump(s, fh, indent=1, sort_keys=True)
    with open(os.path.join(a.results, "TABLE.md"), "w", encoding="utf-8") as fh:
        fh.write(table_md(s))
    print(table_md(s))


if __name__ == "__main__":
    main()
