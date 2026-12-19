"""Do1 row 5 replay 2: per-(kind,need) linear model realised ~ a + b*level_at_move (level = deficit of that need in the
move event; attempt <agent>-aN = agent's Nth kinded move). Fit on learn half only (row5_split.json), score held-out."""
import json, os, collections, statistics as st
from tools.health import reader as R
from tools.health.table import pearson
W = "/home/omegarunner/"
sp = json.load(open("results/dev_round_4/row5_split.json"))
def pairs(runs):
    out = []
    for run in runs:
        mv = collections.defaultdict(list)
        cl = W + run + "/d2/controller_log.jsonl"
        if not os.path.exists(cl): cl = W + run + "/controller_log.jsonl"   # R runs log at the run root
        for l in open(cl):
            if '"event": "move"' in l:
                d = json.loads(l)
                if d.get("kind"): mv[d["agent"]].append(d)
        for p in R.prediction_pairs(R.load_run(W + run)):
            a, n = p["attempt"].rsplit("-a", 1); m = mv[a][int(n) - 1]
            assert m["kind"] == p["kind"], p["attempt"]
            p["level"] = m["levels"][p["need"]]; p["run"] = run.split("/")[-1]; out.append(p)
    return out
learn, held = pairs(sp["learn"]["round3_runs"]), pairs(sp["held_out"]["round3_runs"])
g = collections.defaultdict(list)
for p in learn: g[(p["kind"], p["need"])].append(p)
model = {}
for (k, n), ps in g.items():
    x = [p["level"] for p in ps]; y = [p["realised"] for p in ps]; mx, my = st.fmean(x), st.fmean(y)
    vx = sum((a - mx) ** 2 for a in x)
    b = sum((a - mx) * (c - my) for a, c in zip(x, y)) / vx if vx > 1e-12 else 0.0
    model[f"{k}|{n}"] = {"a": my - b * mx, "b": b, "n": len(ps)}
def pred(p):
    m = model.get(f"{p['kind']}|{p['need']}"); return m["a"] + m["b"] * p["level"] if m else 0.0
def rows(ps, label):
    res = {"n": len(ps), "r_round3": pearson([p["predicted"] for p in ps], [p["realised"] for p in ps]),
           "r_linear": pearson([pred(p) for p in ps], [p["realised"] for p in ps]),
           "r_level_only": pearson([p["level"] for p in ps], [p["realised"] for p in ps])}
    print(label, json.dumps({k: (round(v, 4) if isinstance(v, float) else v) for k, v in res.items()})); return res
out = {"split_commit": "db88844", "n_learn": len(learn), "model": model, "held_out": {}}
out["held_out"]["pooled"] = rows(held, "pooled")
for key in sorted({p["run"] for p in held}): out["held_out"][key] = rows([p for p in held if p["run"] == key], key)
for key in sorted({p["kind"] for p in held}): out["held_out"]["kind:" + key] = rows([p for p in held if p["kind"] == key], "kind:" + key)
for key in sorted({p["need"] for p in held}): out["held_out"]["need:" + key] = rows([p for p in held if p["need"] == key], "need:" + key)
json.dump(out, open("results/dev_round_4/row5_replay_2.json", "w"), indent=1)
