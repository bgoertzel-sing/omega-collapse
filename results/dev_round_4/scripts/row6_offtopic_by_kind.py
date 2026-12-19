"""Do2 row 6: off-topic rate per move kind on the four round-3 logs (work/dev3_runs/do4).
Attribution: a sensor reading for agent A is attributed to A's latest move event before it (same run);
kind None = blocked/hold move (no kinded move). Readings before A's first move are 'pre'."""
import json, os, collections
W = "/home/omegarunner/work/dev3_runs/do4/"
out = {}
for run in ["D2_s0", "D2_s1", "R_s0", "R_s1"]:
    cl = W + run + "/d2/controller_log.jsonl"
    if not os.path.exists(cl): cl = W + run + "/controller_log.jsonl"
    last = {}; c = collections.defaultdict(lambda: [0, 0])
    for l in open(cl):
        d = json.loads(l); e = d.get("event")
        if e == "move": last[d["agent"]] = d.get("kind") or "none"
        elif e == "sensor" and d.get("off_topic") is not None:
            k = last.get(d["agent"], "pre"); c[k][0] += bool(d["off_topic"]); c[k][1] += 1
    tot = [sum(v[0] for v in c.values()), sum(v[1] for v in c.values())]
    out[run] = {"total": {"off": tot[0], "n": tot[1], "rate": round(tot[0] / tot[1], 4)},
                **{k: {"off": v[0], "n": v[1], "rate": round(v[0] / v[1], 4)} for k, v in sorted(c.items())}}
    print(run, json.dumps(out[run]))
json.dump(out, open("results/dev_round_4/row6_offtopic_by_kind.json", "w"), indent=1)
