"""Per-run structural check (sanity gate). usage: check_run.py RUN_DIR ARM; exit 0 ok, 1 refuse."""
import json, sys, os
d, arm = sys.argv[1], sys.argv[2]
exp_rounds = int(sys.argv[3]) if len(sys.argv) > 3 else 200  # launcher passes job rounds; default = seed2 200r
g = json.load(open(os.path.join(d, "gate.json"))); f = json.load(open(os.path.join(d, "flags.json")))
bad = []
if g.get("status") != "ok": bad.append(f"status={g.get('status')}")
if g.get("rounds_done") != exp_rounds: bad.append(f"rounds_done={g.get('rounds_done')}!={exp_rounds}")
if g.get("zero_embeddings") != 0: bad.append(f"zero_embeddings={g.get('zero_embeddings')}")
if g.get("records_written") != g.get("records_indexed"): bad.append("written!=indexed")
if not f.get("start_commit"): bad.append("no start_commit")
if arm == "D" and f.get("bounded_stimulus") is not True: bad.append(f"D bounded_stimulus={f.get('bounded_stimulus')}")
print(json.dumps({"run": d, "arm": arm, "ok": not bad, "bad": bad, "start_commit": f.get("start_commit"),
                  "bounded_stimulus": f.get("bounded_stimulus"), "zero_embeddings": g.get("zero_embeddings"),
                  "rounds_done": g.get("rounds_done")}))
sys.exit(1 if bad else 0)
