"""Compare a mock run's controller_log.jsonl with the committed D2 decisions log (same seed)."""
import hashlib, json, sys
run_dir, ref = sys.argv[1], sys.argv[2]
keep = ("round", "agent", "levels", "disposition", "kind", "chosen_by", "proposed", "contested", "targets")
log = [json.loads(l) for l in open(f"{run_dir}/controller_log.jsonl")]
moves = [x for x in log if x.get("event") == "move"]
rows = [{k: x.get(k) for k in keep} for x in moves]
digest = hashlib.sha256(json.dumps(rows, sort_keys=True, default=str).encode()).hexdigest()
refrows = [json.loads(l) for l in open(ref)]
cores = sorted({x.get("core") for x in moves})
mism = [i for i, (a, b) in enumerate(zip(rows, refrows)) if a != {k: b.get(k) for k in keep}]
disp = {}
for x in moves: disp[x["disposition"]] = disp.get(x["disposition"], 0) + 1
print(json.dumps({"moves": len(rows), "ref_rows": len(refrows), "cores": cores, "digest": digest,
                  "ref_digest_expected": "27ff8f4c077c44a18ce9f05882c098865e38f2930902692e70eee3e78893adac",
                  "digest_match": digest.startswith("27ff8f4c") and digest.endswith("adac"),
                  "row_mismatches": len(mism) + abs(len(rows) - len(refrows)), "first_mismatch": mism[:3],
                  "dispositions": disp}))
