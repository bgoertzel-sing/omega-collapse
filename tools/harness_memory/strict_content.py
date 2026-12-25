"""Strict verdict on the output of cmpchroma.py and cmpstate.py (stdin): strict_content.py AGENTS
Every agent must have one Chroma line and one state line, each OK with equal, non-zero counts. Exit 1 otherwise."""
import re, sys
want, text = int(sys.argv[1]), sys.stdin.read()
bad = []
for kind, pat in (("chroma", r"^(OK|DIFF) (\S+) (\d+) (\d+) in order"), ("state", r"^(OK|DIFF) (\S+) values (\d+) (\d+) ")):
    rows = re.findall(pat, text, re.M)
    if len({r[1] for r in rows}) != want or len(rows) != want: bad.append(f"{kind}: {len(rows)} agents, expected {want}")
    bad += [f"{kind} {n}: {v} {a} {b}" for v, n, a, b in rows if v != "OK" or a != b or a == "0"]
if "collections equal: True" not in text: bad.append("collections not equal")
print("STRICT SAME" if not bad else "STRICT DIFFERENT: " + "; ".join(bad))
sys.exit(bool(bad))
