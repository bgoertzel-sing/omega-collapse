"""Splits one GoalChainer child's memory growth: Python heap, glibc heap, Prolog. Runs inside the v2 environment.
<v2 python> -I -B -X cpu_count=1 child_probe.py REQUESTS.jsonl NEW_STORE_DIR MAX_REQUESTS
Handles requests as gc_runner.serve does, but in-process. One line every 25 requests."""
import ctypes, gc, json, os, sys

class M(ctypes.Structure):
    _fields_ = [(n, ctypes.c_size_t) for n in "arena ordblks smblks hblks hblkhd usmblks fsmblks uordblks fordblks keepcost".split()]
libc = ctypes.CDLL("libc.so.6"); libc.mallinfo2.restype = M
KEYS = ["atoms", "atom_space", "functors", "clauses", "codes", "table_space_used", "stack", "threads"]

def rss():
    with open("/proc/self/status") as fh:
        return next(int(x.split()[1]) / 1024 for x in fh if x.startswith("VmRSS"))

def prolog():
    j = sys.modules.get("janus_swi")
    out = []
    for k in KEYS:
        try: out.append(j.query_once(f"statistics({k}, X)")["X"])
        except Exception as e: out.append(type(e).__name__)
    return out

def main(path, store, limit):
    from goal_chainer.motivation import run_motivation_request
    from goal_chainer.requests import run_request
    from goal_chainer.runtime.budget import RunBudget
    os.makedirs(store)
    with open(path, encoding="utf-8") as fh: rows = [json.loads(x) for x in fh]
    rows = [r["request"] for r in rows if r["pid"] == rows[0]["pid"]][:limit]
    print("request", "rss_mb", "malloc_used_mb", "malloc_free_mb", "py_blocks", "py_objects", *KEYS, "all_thread_stacks", sep="\t")
    failed = 0
    for i, q in enumerate(rows, 1):
        if q.get("motivation"): q["motivation"]["store"] = os.path.join(store, os.path.basename(q["motivation"]["store"]))
        budget = RunBudget(inference_budget=50_000_000, timeout_seconds=120)
        try: (run_request if q.get("operation") == "review" else run_motivation_request)(q, budget=budget)
        except Exception as e:
            failed += 1; print(f"# {i} {type(e).__name__}: {str(e)[:150]}", flush=True)
        sys.modules["janus_swi"].query_once("trim_stacks")
        if i % 25 == 0 or i == len(rows):
            m = libc.mallinfo2()
            print(i, round(rss(), 1), round((m.uordblks + m.hblkhd) / 2**20, 1), round(m.fordblks / 2**20, 1),
                  sys.getallocatedblocks(), len(gc.get_objects()), *prolog(), sep="\t", flush=True)
    print(f"# requests {len(rows)} failed {failed}")

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], int(sys.argv[3]))
