"""Copy a run's log files with dialogue text removed (numbers and ids only).

Any string value that contains whitespace and is longer than 40 characters (move tasks, context items,
agent text in v2 samples) becomes "<text len=N sha256:XXXXXXXXXXXX>". Ids, sha256 digests, paths, model
names and URLs have no spaces and are kept as is.
usage: python -m tools.rt_tools.redact_run_logs SRC_RUN DST_DIR
"""
import hashlib, json, os, re, sys

FILES = ["flags.json", "omega_run.json", "gate.json", "chat_stats.json", "controller_log.jsonl", "d2/controller_log.jsonl"]


def _h(s):
    return "<text len=%d sha256:%s>" % (len(s), hashlib.sha256(s.encode()).hexdigest()[:12])


# dev-round-2 item 3: dialogue-derived fields are redacted wholesale, whatever their length (short context items
# such as a 30-character question would otherwise pass the >40-character rule).
WHOLESALE = {"context_items", "task"}


KEEP = {"builder"}   # provenance string (module names), not dialogue: kept as is


def red(o, key=None):
    if key in KEEP:
        return o
    if key in WHOLESALE:
        if isinstance(o, str):
            return _h(o)
        if isinstance(o, list):
            return [_h(x) if isinstance(x, str) else red(x) for x in o]
    if isinstance(o, dict):
        return {k: red(v, k) for k, v in o.items()}
    if isinstance(o, list):
        return [red(v) for v in o]
    if isinstance(o, str) and len(o) > 40 and re.search(r"\s", o):
        return _h(o)
    return o


def main(src, dst):
    for f in FILES:
        p = os.path.join(src, f)
        if not os.path.exists(p):
            continue
        q = os.path.join(dst, f)
        os.makedirs(os.path.dirname(q), exist_ok=True)
        if f.endswith(".jsonl"):
            with open(p) as i, open(q, "w") as o:
                for line in i:
                    if line.strip():
                        o.write(json.dumps(red(json.loads(line))) + "\n")
        else:
            with open(p) as i, open(q, "w") as o:
                json.dump(red(json.load(i)), o, indent=1)
        print(f, os.path.getsize(p), "->", os.path.getsize(q))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
