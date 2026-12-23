"""M1 measures (docs/MEMGEN_SPEC.md): (a) recency, (b) relevant old ideas, and the plain last-60-messages window.

A memory is scored only from its READ LOG: one row per main turn of an agent, taken right after its context_for:
  {"agent": A, "round": r, "turn": t, "heard": [...], "resident": [...], "shown": [...]}
t is the transcript turn about to be produced. The three lists hold transcript turn numbers: records the agent could
have heard by then, those held in memory, and those in the context text it is given. No embedder is used here.
A callback is known by construction: {"agent": A, "item": i, "callback": c}. Record c refers to the older record i.
MODERATOR (the speaker of generated callbacks, MEMGEN_SPEC.md s7) is heard only: its records count in heard lists like
any record, but a read row or a plant with agent MODERATOR is ignored (replay.py writes none), so it never gets a
recency or a callback row.
"""
from __future__ import annotations

WINDOW = 60       # messages: the comparison window, and the least age of a planted item
RECENT = 20       # newest heard messages that measure (a) looks for
CAP = 60          # most items a memory may hold or show at any read; more makes the run invalid
MODERATOR = "MODERATOR"


def listeners(rows):
    """Rows (reads or plants) of agents only: MODERATOR is heard, never scored."""
    return [r for r in rows if r.get("agent") != MODERATOR]


def window_log(log, n=WINDOW):
    """The comparison memory: holds and shows exactly the last n messages heard."""
    return [dict(r, resident=r["heard"][-n:], shown=r["heard"][-n:], n_items=len(r["heard"][-n:])) for r in log]


def over_cap(log, cap=CAP):
    """Reads that hold or show more than `cap` items. Any such read makes the run invalid for (a) and (b): otherwise a
    memory that never forgets would score 1.0 on (a). Items are counted, not matched records: n_items (every item held,
    also ones that are no transcript record) when the log has it, else the resident records (hand-built logs). The
    replay maps items to records one-to-one, so resident never exceeds n_items; a log where it does is refused."""
    for r in log:
        if "n_items" in r and len(set(r["resident"])) > r["n_items"]:
            raise ValueError(f"read at turn {r['turn']}: {len(set(r['resident']))} resident records > {r['n_items']} items")
    return [r for r in log if max(r.get("n_items", len(set(r["resident"]))), len(set(r["shown"]))) > cap]


def passes_recency(log, mark, cap=CAP):
    """(a) verdict: no read over the cap, and every agent's recency reaches the mark."""
    v = recency(log)
    return bool(v) and not over_cap(log, cap) and min(v.values()) >= mark


def recency(log, recent=RECENT, warmup=WINDOW):
    """(a): per agent, the mean over its reads of |newest `recent` heard messages that are resident| / recent.
    Reads with fewer than `warmup` heard messages are skipped: there a memory of 60 can simply hold everything."""
    out = {}
    for r in listeners(log):
        if len(r["heard"]) >= warmup:
            new = r["heard"][-recent:]
            out.setdefault(r["agent"], []).append(len(set(new) & set(r["resident"])) / recent)
    return {a: sum(v) / len(v) for a, v in out.items()}


def callbacks(log, plants, min_age=WINDOW):
    """(b): one row per planted callback. t1 = the agent's first read that has heard the callback; t2 = its next read.
    recalled = item shown at t1; used = item shown at t1 AND at t2. Raises if a plant breaks the construction."""
    by = {}
    for r in sorted(listeners(log), key=lambda r: r["turn"]):
        by.setdefault(r["agent"], []).append(r)
    rows = []
    for p in listeners(plants):
        reads = by.get(p["agent"], [])
        k = next((i for i, r in enumerate(reads) if p["callback"] in r["heard"]), None)
        if k is None or k + 1 >= len(reads):
            raise ValueError(f"callback without two later reads: {p}")
        r1, r2 = reads[k], reads[k + 1]
        if p["item"] not in r1["heard"]:
            raise ValueError(f"item was never heard: {p}")
        age = len(r1["heard"]) - 1 - r1["heard"].index(p["item"])       # messages heard after the item
        if age < min_age:
            raise ValueError(f"item is only {age} messages old: {p}")
        one = p["item"] in r1["shown"]
        held = p["item"] in r1["resident"] and p["item"] in r2["resident"]      # diagnostic only, never scored
        rows.append(dict(p, age=age, recalled=one, used=one and p["item"] in r2["shown"], held=held))
    return rows


def used_rate(rows):
    return sum(r["used"] for r in rows) / len(rows) if rows else None
