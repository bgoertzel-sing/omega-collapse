# same replies apart from exactly two work counters? also the largest counter against the 20M budget
import json, sys
A, B = ([json.loads(x) for x in open(p)] for p in sys.argv[1:3]); want = int(sys.argv[3])
top = [0, 0]
def strip(r, k):
    res = r.get("result")
    if isinstance(res, dict):
        top[k] = max(top[k], res.pop("inferences", 0) or 0)
        e = (res.get("review") or {}).get("engine") if isinstance(res.get("review"), dict) else None
        if isinstance(e, dict): top[k] = max(top[k], e.pop("inferences", 0) or 0)
    return r
bad = [i for i, (a, b) in enumerate(zip(A, B), 1) if strip(a, 0) != strip(b, 1)]
ok = len(A) == len(B) == want and not bad and all(r["ok"] for r in A + B)
print("SAME apart from inference counters" if ok else "DIFFERENT", "lines", len(A), len(B), "differing", bad[:20], "max inferences", top, "budget 20000000")
sys.exit(not ok)
