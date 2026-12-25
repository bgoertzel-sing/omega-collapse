"""Compare two run folders (default base200, trim200), also while running.
Masked: run name, dates/times, long digit ids, and the same-second counter in ep-note ids. Counts what was masked away.
Line files: common complete lines. sqlite: rows per table, common part, read only. Chroma index folders have random
names: listed by count only, NOT compared."""
import os
import re, sqlite3, sys
from pathlib import Path
ROOT = Path(os.environ["HMEM_RUNS"])
NA, NB = (sys.argv[1:3] if len(sys.argv) > 2 else ("base200", "trim200"))
A, B = ROOT / NA, ROOT / NB
T = rb"(\d{4}-\d\d-\d\d[T ]\d\d[:\-]?\d\d[:\-]?\d\d(\.\d+)?Z?|\d{8}[T_\-]\d{6}(\d+)?Z?)"
def norm(b):
    b = b.replace(NA.encode(), b"RUN").replace(NB.encode(), b"RUN")
    b = re.sub(rb"(ep-note-)" + T + rb"(-\d+)?", rb"\1<ID>", b)
    b = re.sub(T, b"<T>", b)
    return re.sub(rb"\b\d{10,}(\.\d+)?\b", b"<N>", b)
def files(r):
    return {p.relative_to(r).as_posix() for p in r.rglob("*") if p.is_file()}
def common(tag, x, y, n):
    k = min(len(x), len(y))
    d = [i for i in range(k) if x[i] != y[i]]
    print("OK  " if not d else "DIFF", tag, len(x), len(y), "differing in common part", len(d), n)
    for i in d[:1]:
        p, q = x[i], y[i]
        j = next((j for j in range(min(len(p), len(q))) if p[j] != q[j]), min(len(p), len(q)))
        print("     at", i, "B", p[max(0, j - 60):j + 80], "\n          T", q[max(0, j - 60):j + 80])
def tables(p):
    c = sqlite3.connect(f"file:{p}?mode=ro", uri=True, timeout=3)
    out = {}
    for (t, sql) in c.execute("select name, sql from sqlite_master where type='table'").fetchall():
        if t.startswith("sqlite_") or (sql or "").upper().startswith("CREATE VIRTUAL") or "fts" in t:
            continue
        out[t] = [norm(repr(r).encode()) for r in c.execute(f'select * from "{t}"')]
    c.close()
    return out
fa, fb = files(A), files(B)
ia, ib = ([x for x in f if x.startswith("rag_database/") and x.count("/") > 1] for f in (fa, fb))
print("chroma index files (not compared):", len(ia), len(ib))
for n in sorted((fa ^ fb) - set(ia) - set(ib)):
    print("only in", NA if n in fa else NB, n)
for n in sorted((fa & fb) - set(ia)):
    if n.endswith(("-wal", "-shm")):
        continue
    if n.endswith(".sqlite3"):
        try:
            x, y = tables(A / n), tables(B / n)
        except sqlite3.Error as e:
            print("NOT READ", n, e)
            continue
        for t in sorted(set(x) | set(y)):
            common("rows", x.get(t, []), y.get(t, []), n + ":" + t)
        continue
    a, b = (A / n).read_bytes(), (B / n).read_bytes()
    x, y = norm(a), norm(b)
    if x == y:
        print("OK   same", "raw" if a == b else "masked", len(a), n)
    elif n.endswith((".jsonl", ".txt", ".log", ".metta")):
        common("lines", x.split(b"\n")[:-1], y.split(b"\n")[:-1], n)
    else:
        print("BYTES differ (expected while rounds differ)", len(a), len(b), n)
