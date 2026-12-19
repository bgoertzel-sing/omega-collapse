"""Do1 row 5 replay 3: split v2 (e0be12b): learn = rounds 1-100 of each log, held-out = rounds 101-200.
Same two model families as replays 1-2, refitted unchanged: per-(kind,need) mean, per-(kind,need) linear on level at move."""
import json, os, collections, statistics as st
from tools.health import reader as R
from tools.health.table import pearson
W = "/home/omegarunner/"
sp = json.load(open("results/dev_round_4/row5_split_v2.json"))
allp = []
for run in sp["logs"]["round3"]:
    cl = W + run + "/d2/controller_log.jsonl"
    if not os.path.exists(cl): cl = W + run + "/controller_log.jsonl"
    mv = collections.defaultdict(list)
    for l in open(cl):
        if '"event": "move"' in l:
            d = json.loads(l)
            if d.get("kind"): mv[d["agent"]].append(d)
    for p in R.prediction_pairs(R.load_run(W + run)):
        a, n = p["attempt"].rsplit("-a", 1); m = mv[a][int(n) - 1]
        assert m["kind"] == p["kind"], p["attempt"]
        p.update(level=m["levels"][p["need"]], round=m["round"], run=run.split("/")[-1]); allp.append(p)
learn = [p for p in allp if p["round"] <= 100]; held = [p for p in allp if p["round"] > 100]
g = collections.defaultdict(list)
for p in learn: g[(p["kind"], p["need"])].append(p)
mean_t, lin = {}, {}
for (k, n), ps in g.items():
    x = [p["level"] for p in ps]; y = [p["realised"] for p in ps]; mx, my = st.fmean(x), st.fmean(y)
    vx = sum((a - mx) ** 2 for a in x)
    b = sum((a - mx) * (c - my) for a, c in zip(x, y)) / vx if vx > 1e-12 else 0.0
    mean_t[f"{k}|{n}"] = my; lin[f"{k}|{n}"] = {"a": my - b * mx, "b": b, "n": len(ps)}
def pm(p): return mean_t.get(f"{p['kind']}|{p['need']}", 0.0)
def pl(p):
    m = lin.get(f"{p['kind']}|{p['need']}"); return m["a"] + m["b"] * p["level"] if m else 0.0
def rows(ps, label):
    y = [p["realised"] for p in ps]
    res = {"n": len(ps), "r_round3": pearson([p["predicted"] for p in ps], y), "r_mean": pearson([pm(p) for p in ps], y),
           "r_linear": pearson([pl(p) for p in ps], y), "r_level_only": pearson([p["level"] for p in ps], y)}
    print(label, json.dumps({k: (round(v, 4) if isinstance(v, float) else v) for k, v in res.items()})); return res
out = {"split_commit": "e0be12b", "n_learn": len(learn), "n_held": len(held), "mean_table": mean_t, "linear": lin, "held_out": {}}
out["held_out"]["pooled"] = rows(held, "pooled")
for key in sorted({p["run"] for p in held}): out["held_out"][key] = rows([p for p in held if p["run"] == key], key)
for key in sorted({p["kind"] for p in held}): out["held_out"]["kind:" + key] = rows([p for p in held if p["kind"] == key], "kind:" + key)
json.dump(out, open("results/dev_round_4/row5_replay_3.json", "w"), indent=1)
