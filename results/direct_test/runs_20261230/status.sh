#!/bin/bash
# Status only: rounds, 429s, peaks, checks, memory, disk. Prints no transcript text and no score.
cd ~/work/oc-dtc; date -u +%T
echo "launchers: $(ps -eo comm,args | grep -c '^python.*[d]irect_test\.launch')"
python3 - <<'P'
import json, os, time
from pathlib import Path
R = Path("runs/direct")
for f in sorted(R.glob("*.pid")):
    n = f.stem; d = R / n; last = None
    try:
        for x in open(d / "transcript.jsonl"):
            try: last = json.loads(x)["round"]
            except Exception: pass
        s = json.load(open(d / "chat_stats.json"))
        st = {k: s[k] for k in ("calls", "retries", "rate_limited", "empty")}; age = round(time.time() - s["t"])
    except Exception as e: st, age = type(e).__name__, None
    pk = R / f"{n}.peak"; ck = R / f"{n}.check"
    print(n, "alive" if os.path.exists("/proc/" + f.read_text().split()[0]) else "gone", "round", last, st, "last call s ago", age,
          "peak GB", round(int(pk.read_text()) / 1e9, 2) if pk.exists() else None, "check", ck.read_text().strip() if ck.exists() else "-")
P
cat runs/launch.log
C=/sys/fs/cgroup/system.slice/omegarunner-iter.service; awk -v m=$(cat $C/memory.max) -v c=$(cat $C/memory.current) '/^inactive_file /{printf "launcher free: %.2f GB of %.2f\n",(m-c+$2)/1e9,m/1e9}' $C/memory.stat
df -h / | tail -n 1; echo "HEAD $(git rev-parse --short HEAD), status lines $(git status --short | wc -l)"
