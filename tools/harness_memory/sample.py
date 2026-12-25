"""Run a command and record its memory per round. Usage: sample.py OUT.tsv RUN_DIR -- CMD...
One row per new round seen in RUN_DIR/transcript.jsonl (and at the end): seconds, round, main process RSS / PSS, number
of children, children RSS / PSS sum, total PSS (shared pages counted once), total RSS; MB. Peaks over 1 s samples go to
OUT.tsv.peak.json."""
import json
import os
import subprocess
import sys
import time

import psutil


def mem(p):
    m = p.memory_full_info()
    return m.rss / 2**20, m.pss / 2**20


def last_round(path):
    try:
        with open(path, "rb") as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - 8192))
            return json.loads(f.read().rstrip(b"\n").split(b"\n")[-1])["round"]
    except (OSError, ValueError, KeyError):
        return 0


def main(out, run, cmd):
    t0 = time.time()
    p = psutil.Popen(cmd)
    peak = {"main_rss": 0, "children_rss": 0, "total_rss": 0, "total_pss": 0}
    seen = -1
    with open(out, "w") as f:
        f.write("s\tround\tmain_rss\tmain_pss\tn_children\tchildren_rss\tchildren_pss\ttotal_pss\ttotal_rss\n")
        while p.poll() is None:
            try:
                mr, mp = mem(p)
                ch = []
                for c in p.children(recursive=True):
                    try:
                        ch.append(mem(c))
                    except psutil.Error:
                        pass
                cr, cp = sum(x[0] for x in ch), sum(x[1] for x in ch)
            except psutil.Error:
                break
            for k, v in (("main_rss", mr), ("children_rss", cr), ("total_rss", mr + cr), ("total_pss", mp + cp)):
                peak[k] = max(peak[k], round(v))
            r = last_round(os.path.join(run, "transcript.jsonl"))
            if r != seen:
                seen = r
                f.write("%.0f\t%d\t%.0f\t%.0f\t%d\t%.0f\t%.0f\t%.0f\t%.0f\n"
                        % (time.time() - t0, r, mr, mp, len(ch), cr, cp, mp + cp, mr + cr))
                f.flush()
            time.sleep(1)
    peak.update(exit=p.wait(), seconds=round(time.time() - t0), last_round=seen)
    json.dump(peak, open(out + ".peak.json", "w"))
    print(peak)
    return peak["exit"]


if __name__ == "__main__":
    i = sys.argv.index("--")
    sys.exit(main(sys.argv[1], sys.argv[2], sys.argv[i + 1:]))
