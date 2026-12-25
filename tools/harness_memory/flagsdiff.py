"""Exit 0 if flags.json of two runs differs only in elapsed time and commit fields. Usage: flagsdiff.py A B"""
import os
import json, sys
a, b = [json.load(open(os.path.join(os.environ['HMEM_RUNS'], n, 'flags.json'))) for n in sys.argv[1:3]]
def d(x, y, p=""):
    if isinstance(x, dict) and isinstance(y, dict):
        for k in sorted(set(x) | set(y)): yield from d(x.get(k, "<missing>"), y.get(k, "<missing>"), p + "/" + k)
    elif x != y: yield p, str(x)[:80], str(y)[:80]
r = list(d(a, b))
for t in r: print("flags", *t, sep="  ")
sys.exit(any("elapsed" not in t[0] and "commit" not in t[0] for t in r))
