# which reply fields differ between two recycle_probe result files: A B
import json, re, sys, collections
A, B = ([json.loads(x) for x in open(p)] for p in sys.argv[1:3])
paths, lines, ex = collections.Counter(), collections.defaultdict(list), {}
def walk(a, b, p, i):
    if type(a) is type(b) and isinstance(a, dict):
        for k in sorted(set(a) | set(b)): walk(a.get(k, "<absent>"), b.get(k, "<absent>"), p + "/" + k, i)
    elif type(a) is type(b) and isinstance(a, list) and len(a) == len(b):
        for x, y in zip(a, b): walk(x, y, p + "/*", i)
    elif a != b:
        paths[p] += 1; ex.setdefault(p, (i, str(a)[:140], str(b)[:140]))
        if i not in lines[p]: lines[p].append(i)
for i, (a, b) in enumerate(zip(A, B), 1): walk(a, b, "", i)
print("lines", len(A), len(B), "differing lines", sorted({i for v in lines.values() for i in v}))
for p, n in paths.most_common(25): print(n, p, "lines", lines[p][:12], "\n    A", ex[p][1], "\n    B", ex[p][2], "(line %d)" % ex[p][0])
