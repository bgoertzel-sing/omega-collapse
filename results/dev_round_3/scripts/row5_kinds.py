"""Do5 row 5: predicted vs realised need reduction per kind (and per need). Usage: row5_kinds.py RUN..."""
import sys, json, collections, statistics as st
from tools.health import reader as R
from tools.health.table import pearson
out = {}
for run in sys.argv[1:]:
    p = R.prediction_pairs(R.load_run("/home/omegarunner/work/dev3_runs/do4/" + run)) or []
    g = collections.defaultdict(list)
    for x in p:
        g[("kind", x["kind"])].append(x); g[("need", x["need"])].append(x)
    res = {}
    for (t, k), xs in sorted(g.items(), key=lambda kv: str(kv[0])):
        pr = [a["predicted"] for a in xs]; re_ = [a["realised"] for a in xs]
        r = pearson(pr, re_) if len(xs) >= 3 else None
        res[f"{t}:{k}"] = {"n": len(xs), "r": None if r is None else round(r, 3),
                           "pred_mean": round(st.mean(pr), 4), "real_mean": round(st.mean(re_), 4),
                           "pred_sd": round(st.pstdev(pr), 4), "real_sd": round(st.pstdev(re_), 4)}
    out[run] = res
    print("==", run, "pairs", len(p))
    for k, v in res.items(): print(f"  {k:24s} n={v['n']:4d} r={v['r']} pred={v['pred_mean']}±{v['pred_sd']} real={v['real_mean']}±{v['real_sd']}")
json.dump(out, open("row5_kinds.json", "w"), indent=1)
