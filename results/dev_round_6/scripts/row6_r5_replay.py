"""Do2 replay gate (before any LLM run): send every kinded move of round-5 R_s0/R_s1/D2g_s0/D2g_s1 through the changed
production gate (drive.TargetChooser.eligible for develop_neglected / connect_clusters, on_topic_text for far_recall;
objection / predict / revive_stale were already gated in round 5), with the production embedder (BgeEmbedder) and the
drive_hook topic_sim formula. A move is lost if any of its targets fails the gate (connect_clusters needs both).
Row 6 after = off-topic readings minus those attributed to lost moves (mover's next reading, as r5_targets.json).
Structural check: refuse if a target has no text or a gate decision differs from the analysis (sim >= cut)."""
import json, collections, numpy as np
from omega_harness import drive as D
from omega_harness import drive_hook as H
from omega_collapse.memgoal.agenda import Agenda, Atom
from omega_collapse.memgoal.embed import BgeEmbedder
B_RATE = 137 / 2725   # B replay row 6 (round 4/5 report; b_replay r4 == r3)
NEW = ("develop_neglected", "connect_clusters", "far_recall")
rows = json.load(open("/home/omegarunner/work/dev6_runs/r5_targets_fulltext.json"))
emb = BgeEmbedder(); assert emb.name == H.TOPIC_GATE_EMBEDDER
W = "/home/omegarunner/work/dev5_runs/do3/"
out, mism, maxdiff = {}, 0, 0.0
for run in ["R_s0", "R_s1", "D2g_s0", "D2g_s1"]:
    topic = json.load(open(W + run + "/omega_run.json"))["topic"]
    tv = np.asarray(emb.embed([topic])[0], dtype=np.float32); tv = tv / (np.linalg.norm(tv) or 1.0)
    cache = {}
    def topic_sim(text, _tv=tv):
        if text not in cache:
            cache[text] = np.asarray(emb.embed([text])[0], dtype=np.float32)
        v = cache[text]; return float(v @ _tv / (np.linalg.norm(v) or 1.0))
    allr = [r for r in rows if r["run"] == run]
    per = collections.defaultdict(lambda: {"n": 0, "off": 0, "lost": 0, "off_lost": 0})
    for r in allr:
        k = r["kind"]; c = per[k]; c["n"] += 1; c["off"] += r["off_topic"]
        if k not in NEW:
            continue
        assert r["items"] and all(r["items"]), "target without text"
        tc = D.TargetChooser("replay", seed=0); tc.topic_sim = topic_sim
        if k == "far_recall":
            keep_each = [tc.on_topic_text(t) for t in r["items"]]
            sims = [tc._sim_cache[("text", t)] for t in r["items"]]
        else:
            ag = Agenda()
            for i, t in enumerate(r["items"]):
                ag.add(Atom("Proposal", "P%d" % (i + 1), text=t, speaker="other", sti=1.0))
            el = {p.id for p in tc.eligible(k, ag)}
            keep_each = ["P%d" % (i + 1) in el for i in range(len(r["items"]))]
            sims = [tc._sim_cache["P%d" % (i + 1)] for i in range(len(r["items"]))]
        maxdiff = max([maxdiff] + [abs(a - b) for a, b in zip(sims, r["item_sims"])])
        mism += sum(kp != (s >= D.TOPIC_CUT) for kp, s in zip(keep_each, r["item_sims"]))
        if not all(keep_each):
            c["lost"] += 1; c["off_lost"] += r["off_topic"]
    n_all, off_all = len(allr), sum(r["off_topic"] for r in allr)
    lost = sum(c["lost"] for c in per.values()); off_lost = sum(c["off_lost"] for c in per.values())
    n_after, off_after = n_all - lost, off_all - off_lost
    res = {"row6_before": f"{off_all}/{n_all}={off_all/n_all:.4f}", "row6_after": f"{off_after}/{n_after}={off_after/n_after:.4f}",
           "pass_after": off_after / n_after <= B_RATE,
           "by_kind": {k: dict(c, loss_rate=round(c["lost"] / c["n"], 4)) for k, c in sorted(per.items())}}
    out[run] = res; print(run, json.dumps(res))
print("mismatches", mism, "max |sim diff|", round(maxdiff, 6), "cut", D.TOPIC_CUT, "B", round(B_RATE, 4))
assert mism == 0, "gate decision differs from analysis"
json.dump({"runs": out, "mismatches": mism, "max_sim_diff": maxdiff, "cut": D.TOPIC_CUT, "B_rate": B_RATE},
          open("results/dev_round_6/row6_r5_replay.json", "w"), indent=1)
