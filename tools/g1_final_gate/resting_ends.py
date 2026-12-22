"""How often each need sits at exactly 0 or 1 in G1b's stored resting levels (D2g calibration runs only).
Reads needs_D2g_s0.jsonl and needs_D2g_s1.jsonl; never an R run, and never the move kind.
Usage: python resting_ends.py DIR   (DIR holds the two files)"""
import json, sys
from pathlib import Path
Q = {}
for run in ("D2g_s0", "D2g_s1"):
    for line in open(Path(sys.argv[1]) / f"needs_{run}.jsonl"):
        for need, v in json.loads(line)["needs"].items():
            Q.setdefault(need, []).append(v)
print(json.dumps({need: {"reads": len(v), "mean": round(sum(v) / len(v), 4),
                         "at 0": round(sum(x == 0 for x in v) / len(v), 4),
                         "at 1": round(sum(x == 1 for x in v) / len(v), 4),
                         "at 0 or 1": round(sum(x in (0, 1) for x in v) / len(v), 4)}
                  for need, v in Q.items()}, indent=1))
