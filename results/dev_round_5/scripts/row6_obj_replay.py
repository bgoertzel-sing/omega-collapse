"""Do2 replay gate: run the changed TargetChooser.eligible('objection') (drive.py, cut TOPIC_CUT) with the production
embedder (BgeEmbedder) and the drive_hook topic_sim formula over every objection move of round-4 R_s0/R_s1
(work/dev4_runs/do3); compare kept/dropped to the analysis (r4_targets.json, cut 0.45) and report row 6 before/after.
Row 6 after = all off-topic readings minus those attributed to objection moves whose target the gate drops.
Structural check: refuse if any decision differs from the analysis or a target has no text."""
import json, sys, types, numpy as np
from omega_harness import drive as D
from omega_harness import drive_hook as H
from omega_collapse.memgoal.agenda import Agenda, Atom
from omega_collapse.memgoal.embed import BgeEmbedder
B_RATE = 137 / 2725   # B replay row 6 (round 4 report)
rows = json.load(open("/home/omegarunner/work/dev5_runs/r4_targets_fulltext.json"))
emb = BgeEmbedder(); assert emb.name == H.TOPIC_GATE_EMBEDDER
W = "/home/omegarunner/work/dev4_runs/do3/"
out, mism, maxdiff = {}, 0, 0.0
for run in ["R_s0", "R_s1"]:
    topic = json.load(open(W + run + "/omega_run.json"))["topic"]
    tv = np.asarray(emb.embed([topic])[0], dtype=np.float32); tv = tv / (np.linalg.norm(tv) or 1.0)
    def topic_sim(text, _tv=tv):
        v = np.asarray(emb.embed([text])[0], dtype=np.float32)
        return float(v @ _tv / (np.linalg.norm(v) or 1.0))
    allr = [r for r in rows if r["run"] == run]
    obj = [r for r in allr if r["kind"] == "objection"]
    assert all(r["text"] for r in obj), "objection target without text"
    c = {"objection_n": len(obj), "objection_off": 0, "kept": 0, "off_kept": 0}
    for i, r in enumerate(obj):
        ag = Agenda(); ag.add(Atom("Proposal", "P1", text=r["text"], speaker="other", sti=1.0))
        tc = D.TargetChooser("replay", seed=0); tc.topic_sim = topic_sim
        keep = [p.id for p in tc.eligible("objection", ag)] == ["P1"]      # the changed production path
        maxdiff = max(maxdiff, abs(tc._sim_cache["P1"] - r["topic_sim"]))
        mism += keep != (r["topic_sim"] >= 0.45)
        c["objection_off"] += r["off_topic"]; c["kept"] += keep; c["off_kept"] += r["off_topic"] and keep
    # row 6 over all kinded-move readings of this replay set (same attribution as r4_targets: mover's next reading)
    n_all, off_all = len(allr), sum(r["off_topic"] for r in allr)
    n_after = n_all - (c["objection_n"] - c["kept"]); off_after = off_all - (c["objection_off"] - c["off_kept"])
    c.update(row6_before=f"{off_all}/{n_all}={off_all/n_all:.4f}", row6_after=f"{off_after}/{n_after}={off_after/n_after:.4f}",
             pass_after=off_after / n_after <= B_RATE)
    out[run] = c; print(run, json.dumps(c))
print("mismatches", mism, "max |sim diff|", round(maxdiff, 6), "cut", D.TOPIC_CUT, "B", round(B_RATE, 4))
json.dump({"runs": out, "mismatches": mism, "max_sim_diff": maxdiff, "cut": D.TOPIC_CUT, "b_rate": B_RATE},
          open("results/dev_round_5/row6_obj_replay.json", "w"), indent=1)
assert mism == 0, "implementation disagrees with the analysis"
