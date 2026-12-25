"""Name every field that differs in flags.json and omega_run.json of two runs.
json_fields_diff.py RUN_A RUN_B ; exit 0 if only the allowed fields differ, else 1.
Allowed: start_commit, end_commit, elapsed_s (as same_output.py) and drive_status/<agent>/raw/inferences."""
import json, re, sys
from pathlib import Path
OK = re.compile(r"^(/(start_commit|end_commit|elapsed_s)|(/.*)?/drive_status/[^/]+/raw/inferences)$")
def walk(a, b, p, out):
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)): walk(a.get(k, "<absent>"), b.get(k, "<absent>"), f"{p}/{k}", out)
    elif isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        for i, (x, y) in enumerate(zip(a, b)): walk(x, y, f"{p}/{i}", out)
    elif a != b or type(a) is not type(b): out.append((p, a, b))
bad = 0
for n in ("flags.json", "omega_run.json"):
    out = []
    walk(*(json.loads((Path(r) / n).read_text()) for r in sys.argv[1:3]), "", out)
    print(n, len(out), "differing fields")
    for p, a, b in out:
        ok = bool(OK.match(p)); bad += not ok
        print("  ", "allowed" if ok else "NOT ALLOWED", p, str(a)[:80], "|", str(b)[:80])
sys.exit(bool(bad))
