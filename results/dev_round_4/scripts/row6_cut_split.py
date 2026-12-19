"""Do2 row 6: choose the topic-sim cut for predict/revive_stale targets on rounds 1-100 of each round-3 log,
check it on rounds 101-200 (same split rule as row 5, e0be12b). Kept = target cos(bge) to topic >= cut."""
import json
r = json.load(open("results/dev_round_4/row6_targets.json"))
out = {}
for half, f in (("learn", lambda x: x["round"] <= 100), ("held", lambda x: x["round"] > 100)):
    for a in ("R_", "D2"):
        for k in ("predict", "revive_stale"):
            xs = [x for x in r if x["kind"] == k and x["run"].startswith(a) and f(x)]
            for t in (0.40, 0.45, 0.50):
                kp = [x for x in xs if x["topic_sim"] >= t]
                o = {"n": len(xs), "kept": len(kp), "off_all": sum(x["off_topic"] for x in xs),
                     "off_kept": sum(x["off_topic"] for x in kp)}
                out[f"{half}|{a}|{k}|{t}"] = o; print(half, a, k, t, o)
json.dump(out, open("results/dev_round_4/row6_cut_split.json", "w"), indent=1)
