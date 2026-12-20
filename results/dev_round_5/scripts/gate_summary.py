"""Summarise dev5_runs/do3/<run>.gate_check.log: per-kind count, min sim, n below cut. No target text kept."""
import sys, json, collections
out = {}
for path in sys.argv[1:]:
    run = path.rsplit("/", 1)[-1].replace(".gate_check.log", "")
    k = collections.defaultdict(lambda: {"n": 0, "below": 0, "min_sim": 9.0})
    for line in open(path, errors="replace"):
        p = line.split(None, 5)
        if len(p) < 5 or p[4] not in ("OK", "BELOW"):
            continue
        d = k[p[2]]; d["n"] += 1; s = float(p[3]); d["min_sim"] = min(d["min_sim"], s)
        if p[4] != "OK": d["below"] += 1
    out[run] = {kk: {**v, "min_sim": round(v["min_sim"], 4)} for kk, v in k.items()}
print(json.dumps(out, indent=1, sort_keys=True))
