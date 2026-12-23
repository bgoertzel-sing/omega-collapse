"""Compare two mock run folders for MEMGEN harness acceptance 1 (the harness without the new options gives the same
output as before). Usage: same_output.py RUN_A RUN_B -> one line per file, "same" or "DIFFERENT", exit 1 on any
difference. Compared byte for byte: transcript.jsonl, transcript.txt, gate.json, omega_run.json, controller logs and
the agents' <NAME>_log.txt; flags.json after removing the keys that name the code or the clock (start_commit,
end_commit, elapsed_s); the agents' mapping log after removing its "# generated at <time>" lines. Not compared:
rag_database/ (chromadb's sqlite files) and armr/v2 stores (binary stores with their own timestamps).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

VOLATILE_FLAGS = ("start_commit", "end_commit", "elapsed_s")


def norm(name, data):
    if name == "flags.json":
        d = json.loads(data)
        for k in VOLATILE_FLAGS:
            d.pop(k, None)
        return json.dumps(d, sort_keys=True).encode()
    if name == "3agents_models.txt":
        return b"\n".join(x for x in data.split(b"\n") if not x.startswith(b"# generated at "))
    return data


def files(run):
    run = Path(run)
    keep = {"transcript.jsonl", "transcript.txt", "gate.json", "omega_run.json", "flags.json", "3agents_models.txt",
            "controller_log.jsonl"}
    out = {p.relative_to(run).as_posix() for p in run.rglob("*") if p.is_file() and
           (p.name in keep or p.name.endswith("_log.txt")) and "rag_database" not in p.parts and "v2" not in p.parts}
    return out


def main(a, b):
    fa, fb = files(a), files(b)
    bad = 0
    for name in sorted(fa | fb):
        if name not in fa or name not in fb:
            print(f"{name}: only in {'A' if name in fa else 'B'}")
            bad += 1
            continue
        same = norm(Path(name).name, (Path(a) / name).read_bytes()) == norm(Path(name).name, (Path(b) / name).read_bytes())
        print(f"{name}: {'same' if same else 'DIFFERENT'}")
        bad += not same
    print(f"{len(fa | fb)} files, {bad} different")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
