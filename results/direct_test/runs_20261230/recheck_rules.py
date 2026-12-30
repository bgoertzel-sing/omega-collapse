"""Applies tools/direct_test/rules.py again to the per-run numbers in decision.json and compares. No scoring, no endpoint."""
import json, sys
from tools.direct_test import rules
d = json.load(open(sys.argv[1])); R = d["runs"]
def arm(a, f): return [f(v) for k, v in sorted(R.items()) if k.split()[0] == a]
views = {"equal": lambda v: v["equal"]["primary"], "full": lambda v: v["full"]["primary"], "trimmed_to_250_words": lambda v: v["trimmed"]}
bad = 0
def same(name, got, want):
    global bad
    ok = all(abs(got[k] - want[k]) < 1e-9 for k in ("difference", "p_above_0", "p_above_margin")); bad += not ok
    print(name, "same" if ok else "DIFFERENT", round(got["difference"], 4))
for q, (x, y) in {"Q1": ("R", "B"), "Q2": ("D2", "R")}.items():
    for n, f in views.items(): same(f"{q} {n}", rules.compare(arm(x, f), arm(y, f)), d[q][n])
    g = d["arms"][x]; gg = rules.guards(g["jumps"], g["continuity"], d["arms"]["B"]["continuity"])
    c = rules.with_views(d[q]["equal"], d[q]["full"], gg["ok"])["conclusion"]; ok = c == d[q]["conclusion"]; bad += not ok
    print(q, "conclusion", "same" if ok else "DIFFERENT", "|", c, "|", gg)
for s, v in d["secondary"].items():
    x, y = s.split(" - ")
    for n in ("equal", "full"): same(f"{s} {n}", rules.compare(arm(x, views[n]), arm(y, views[n])), v[n])
print("arm means", {a: {n: round(sum(arm(a, f)) / 6, 4) for n, f in views.items()} for a in "B P R D2".split()})
print("differences found:", bad)
