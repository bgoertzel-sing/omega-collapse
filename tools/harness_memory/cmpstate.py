"""Compare _wmtm_state.json of two run folders at equal progress. Masked: dates/times, long digit ids, note ids.
Usage: cmpstate.py A B. Prints the JSON paths that differ."""
import os
import json, re, sys
from collections import Counter
from pathlib import Path
ROOT = Path(os.environ["HMEM_RUNS"]); A, B = (ROOT / x for x in sys.argv[1:3])
T = r"(\d{4}-\d\d-\d\d[T ]\d\d:?\d\d:?\d\d(\.\d+)?Z?|\d{8}[T_\-]\d{6}(\d+)?Z?)"
def norm(s):
    s = re.sub(r"(ep-note-)" + T + r"(-\d+)?", r"\1<ID>", s)
    return re.sub(r"\b\d{10,}(\.\d+)?\b", "<N>", re.sub(T, "<T>", s))
def walk(x, path=""):
    if isinstance(x, dict):
        for k, v in x.items():
            yield from walk(v, path + "/" + norm(str(k)))
    elif isinstance(x, list):
        for v in x:
            yield from walk(v, path + "/[]")
    else:
        yield path, norm(repr(x))
fs = sorted(p.relative_to(A) for p in A.glob("armr/agents/*/wmtm/_wmtm_state.json"))
print(len(fs), "state files")
for f in fs:
    a, b = (Counter(walk(json.loads((r / f).read_text()))) for r in (A, B))
    d, e = a - b, b - a
    print("DIFF" if d or e else "OK", f.parts[2], "values", sum(a.values()), sum(b.values()), "only A", sum(d.values()), "only B", sum(e.values()))
    for (p, v), c in list(d.items())[:3]: print("   A", p[:120], v[:120], c)
    for (p, v), c in list(e.items())[:3]: print("   B", p[:120], v[:120], c)
