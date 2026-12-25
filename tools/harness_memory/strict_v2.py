"""Strict verdict on the v2 store lines of cmp200.py output (stdin): strict_v2.py AGENTS
Every agent's store must show tables events, event_keys and metadata, each OK with equal, non-zero row counts."""
import re, sys
want, text = int(sys.argv[1]), sys.stdin.read()
rows = re.findall(r"^(OK|DIFF)\s+rows (\d+) (\d+) differing in common part (\d+) armr/v2/(\S+?)\.sqlite3:(\S+)", text, re.M)
bad = [f"{n}:{t} {v} {a} {b} differing {d}" for v, a, b, d, n, t in rows if v != "OK" or a != b or a == "0" or d != "0"]
stores = {}
for r in rows: stores.setdefault(r[4], []).append(r[5])
if len(stores) != want: bad.append(f"{len(stores)} stores, expected {want}")
bad += [f"{n}: tables {sorted(t)}" for n, t in stores.items() if sorted(t) != ["event_keys", "events", "metadata"]]
print("STRICT V2 SAME" if not bad else "STRICT V2 DIFFERENT: " + "; ".join(bad))
sys.exit(bool(bad))
