"""Do1 row 5: fit per-(kind, need) mean need reduction on the learning half (row5_split.json), replay on held-out.
Predictors compared on the SAME held-out samples: round-3 (v2 running mean/prior, as logged) vs learned table."""
import json, sys, collections, statistics as st
from tools.health import reader as R
from tools.health.table import pearson
W = "/home/omegarunner/"
sp = json.load(open("results/dev_round_4/row5_split.json"))
def pairs(runs):
    out = []
    for run in runs:
        for p in R.prediction_pairs(R.load_run(W + run)):
            p["run"] = run.split("/")[-1]; out.append(p)
    return out
learn, held = pairs(sp["learn"]["round3_runs"]), pairs(sp["held_out"]["round3_runs"])
acc = collections.defaultdict(list)
for p in learn: acc[(p["kind"], p["need"])].append(p["realised"])
need_acc = collections.defaultdict(list)
for p in learn: need_acc[p["need"]].append(p["realised"])
table = {f"{k}|{n}": {"mean": st.fmean(v), "n": len(v)} for (k, n), v in sorted(acc.items())}
need_mean = {n: st.fmean(v) for n, v in need_acc.items()}
def learned(p):
    t = table.get(f"{p['kind']}|{p['need']}"); return t["mean"] if t else need_mean.get(p["need"], 0.0)
def rows(ps, label):
    res = {"n": len(ps), "r_round3": pearson([p["predicted"] for p in ps], [p["realised"] for p in ps]),
           "r_learned": pearson([learned(p) for p in ps], [p["realised"] for p in ps]),
           "r_need_only": pearson([need_mean.get(p["need"], 0.0) for p in ps], [p["realised"] for p in ps])}
    print(label, json.dumps({k: (round(v, 4) if isinstance(v, float) else v) for k, v in res.items()})); return res
out = {"split_commit": "db88844", "n_learn": len(learn), "table": table, "need_mean": need_mean, "held_out": {}}
out["held_out"]["pooled"] = rows(held, "pooled")
for run in sorted({p["run"] for p in held}):
    out["held_out"][run] = rows([p for p in held if p["run"] == run], run)
for k in sorted({p["kind"] for p in held}):
    out["held_out"]["kind:" + k] = rows([p for p in held if p["kind"] == k], "kind:" + k)
json.dump(out, open("results/dev_round_4/row5_replay_1.json", "w"), indent=1)
