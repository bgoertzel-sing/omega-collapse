"""Absolute sensor levels per run from LIVE controller_log sensor records (no replay; replay uptake differs, see canary).
Usage: python3 abs_levels.py OLD_THRESHOLDS.json RUN_DIR... > out.json"""
import json, sys, os
NEEDS = ("novelty", "coherence", "uptake", "closure")
def pct(xs, q):
    xs = sorted(xs); i = q * (len(xs) - 1); lo = int(i); hi = min(lo + 1, len(xs) - 1)
    return xs[lo] + (xs[hi] - xs[lo]) * (i - lo)
old = json.load(open(sys.argv[1]))["threshold"]
out = {"old_thresholds": old, "runs": {}}
for run in sys.argv[2:]:
    logs = [p for p in (os.path.join(run, "d2", "controller_log.jsonl"), os.path.join(run, "controller_log.jsonl")) if os.path.exists(p)]
    recs = [r for r in map(json.loads, open(logs[0])) if r.get("event") == "sensor"]
    if not recs: raise SystemExit(f"{run}: no sensor records")
    res = {"log": logs[0], "n": len(recs)}
    for n in NEEDS:
        xs = [r["levels"][n] for r in recs]
        if any(not (0 <= x <= 1) for x in xs): raise SystemExit(f"{run}: {n} level outside [0,1]")
        res[n] = {"p10": round(pct(xs, .1), 4), "p50": round(pct(xs, .5), 4), "p90": round(pct(xs, .9), 4),
                  "share_ge_old_abs": round(sum(x >= old[n] for x in xs) / len(xs), 4),
                  "share_fired_live": round(sum(bool(r["fired"][n]) for r in recs) / len(recs), 4)}
    out["runs"][os.path.basename(run.rstrip("/"))] = res
json.dump(out, sys.stdout, indent=1, sort_keys=True); print()
