"""Chroma records by content: per collection (agent) name, records in insertion order, metadata as a sorted set.
Masked: random UUIDs, dates/times, long digit ids. Usage: cmpchroma.py [A B]"""
import os
import re, sqlite3, sys
from collections import defaultdict
NA, NB = (sys.argv[1:3] if len(sys.argv) > 2 else ("base200", "trim200"))
def norm(s):
    s = re.sub(r"[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}", "<U>", s)
    s = re.sub(r"\d{4}-\d\d-\d\d[T ]\d\d:?\d\d:?\d\d(\.\d+)?Z?", "<T>", s)
    return re.sub(r"\d{10,}(\.\d+)?", "<N>", s)
def load(n):
    c = sqlite3.connect(f"file:{os.environ['HMEM_RUNS']}/{n}/rag_database/chroma.sqlite3?mode=ro", uri=True, timeout=3)
    c.execute("begin")
    meta = defaultdict(list)
    for r in c.execute("select id, key, string_value, int_value, float_value, bool_value from embedding_metadata"):
        meta[r[0]].append(norm(repr(r[1:])))
    out = defaultdict(list)
    for i, eid, name in c.execute("select e.id, e.embedding_id, c.name from embeddings e join segments s on "
                                  "s.id=e.segment_id join collections c on c.id=s.collection order by e.id"):
        out[name].append((norm(eid), sorted(meta[i])))
    return out
from collections import Counter
a, b = load(NA), load(NB)
print("collections equal:", sorted(a) == sorted(b), len(a))
for n in sorted(set(a) | set(b)):
    x, y = a[n], b[n]; k = min(len(x), len(y))
    d = [i for i in range(k) if x[i] != y[i]]
    keys = Counter(); ex = []
    for i in d:
        p, q = set(x[i][1]) - set(y[i][1]), set(y[i][1]) - set(x[i][1])
        if x[i][0] != y[i][0]: keys["<record id>"] += 1
        for z in {t.split(",")[0] for t in p | q}: keys[z] += 1
        if len(ex) < 2: ex.append((i, x[i][0], y[i][0], [t[:200] for t in sorted(p)], [t[:200] for t in sorted(q)]))
    # same records regardless of order, over the rounds both runs have completed
    print("DIFF" if d else "OK", n, len(x), len(y), "in order, differing:", len(d), dict(keys))
    print("   unordered, first", k, ": only in A", sum((Counter(map(repr, x[:k])) - Counter(map(repr, y[:k]))).values()))
    for e in ex: print("  ", e)
