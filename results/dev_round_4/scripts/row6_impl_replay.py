"""Do2 row 6 implementation replay: run the committed TargetChooser.on_topic (drive.py, cut TOPIC_CUT) with the
production embedder (BgeEmbedder, pinned revision) and the drive_hook topic_sim formula over every predict /
revive_stale target of the 4 round-3 logs; compare kept/dropped to the analysis (row6_targets.json, cut 0.45)
and report off-topic before/after per arm x kind x half. Structural check: refuse if any decision differs."""
import json, types, numpy as np
from omega_harness import drive as D
from omega_harness import drive_hook as H
from omega_collapse.memgoal.embed import BgeEmbedder
rows = json.load(open("/home/omegarunner/work/dev4_runs/row6_targets_fulltext.json"))  # needs full text; committed row6_targets.json has it hashed
W = "/home/omegarunner/work/dev3_runs/do4/"
emb = BgeEmbedder(); assert emb.name == H.TOPIC_GATE_EMBEDDER
out, mism, maxdiff = {}, 0, 0.0
for run in sorted({r["run"] for r in rows}):
    topic = json.load(open(W + run + "/omega_run.json"))["topic"]
    tv = np.asarray(emb.embed([topic])[0], dtype=np.float32); tv = tv / (np.linalg.norm(tv) or 1.0)
    def topic_sim(text, _tv=tv):
        v = np.asarray(emb.embed([text])[0], dtype=np.float32)
        return float(v @ _tv / (np.linalg.norm(v) or 1.0))
    tc = D.TargetChooser("replay", seed=0); tc.topic_sim = topic_sim
    for i, r in enumerate(x for x in rows if x["run"] == run and x["kind"] in ("predict", "revive_stale")):
        keep = tc.on_topic(types.SimpleNamespace(id=f"{run}:{i}", text=r["text"]))
        sim = float(r["topic_sim"]); maxdiff = max(maxdiff, abs(sim - tc._sim_cache[f"{run}:{i}"]))
        mism += keep != (sim >= 0.45)
        off = str(r["off_topic"]) == "True"; half = "learn" if int(r["round"]) <= 100 else "held"
        c = out.setdefault(f"{run[:2]}|{r['kind']}|{half}", {"n": 0, "off": 0, "kept": 0, "off_kept": 0})
        c["n"] += 1; c["off"] += off; c["kept"] += keep; c["off_kept"] += off and keep
for k in sorted(out): print(k, out[k])
print("mismatches", mism, "max |sim diff|", round(maxdiff, 6), "cut", D.TOPIC_CUT)
json.dump({"cells": out, "mismatches": mism, "max_sim_diff": maxdiff, "cut": D.TOPIC_CUT},
          open("results/dev_round_4/row6_impl_replay.json", "w"), indent=1)
assert mism == 0, "implementation disagrees with the analysis"
