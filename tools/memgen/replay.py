"""Replay a finished transcript through the WMTM provider and write the READ LOG that tools/memgen/measures.py scores
(docs/MEMGEN_SPEC.md). Optionally overlays planted facts and callbacks first (tools/memgen/plant.py).

Loop as in wmtm tools/omega_turnover_replay.py (65cb77a): a main turn is the first record of a speaker in a round; its
query is move.task, else the previous record's text, else the topic; context_for(speaker, q[, hide_round]) is called,
the read is logged, then every agent observes the record.

Repeatable (order item 7): the wall clock is replaced by a counter before WMTM is used (time.time, time.monotonic,
time.perf_counter and the journal's datetime all advance 1 ms per call), PYTHONHASHSEED must be 0, and torch runs on
one thread. WMTM's 20 s time_budget and 15 s cycle_budget then count clock calls, not seconds, so machine load cannot
change which phases run. Every budget check that answers "over budget" is counted; a replay with any such check is
marked invalid (budget_trips > 0), so a result never rests on a skipped phase.

MODERATOR records (generated runs, MEMGEN_SPEC.md s7: the planted callbacks) are heard only: every agent observes
them, but MODERATOR is no agent: no memory of its own, no read row (so no recency row and no callback row).

Usage: replay.py --transcript T.jsonl --out read_log.json [--plants plants.json [--generated]] [--max-records N]
--generated: the plants are already in the transcript (a planned run's plants.json, written by s1_run --plan); they
are scored as they are, with no overlay and no plant dropped.
Flag on: WMTM_WM_TURNOVER=1 in the environment; off: unset. WMTM_PATH = the WMTM checkout (65cb77a).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[2]
_CLOCK = [1.8e9]


def install_clock():
    for m in ("numpy", "pandas", "sklearn", "torch", "sentence_transformers"):   # import with the real clock first
        try:
            __import__(m)
        except Exception:
            pass
    try:
        import torch
        torch.set_num_threads(1)
    except Exception:
        pass
    import datetime as _dt
    import time as _t
    import types

    def tick():
        _CLOCK[0] += 0.001
        return _CLOCK[0]
    _t.time = _t.monotonic = _t.perf_counter = tick

    class _DT(_dt.datetime):
        @classmethod
        def now(cls, tz=None):
            return _dt.datetime.fromtimestamp(tick(), tz)

        @classmethod
        def utcnow(cls):
            return _dt.datetime.utcfromtimestamp(tick())
    import wmtm.journal as wj
    wj.datetime = types.SimpleNamespace(datetime=_DT, timezone=_dt.timezone, timedelta=_dt.timedelta)


def count_budget_trips():
    """Wrap WMTM._budget_ok so every False (a phase skipped for time) is counted."""
    import wmtm.api as api
    trips = [0]
    orig = api.WMTM._budget_ok

    def ok(self, limit=None):
        r = orig(self, limit)
        trips[0] += (not r)
        return r
    api.WMTM._budget_ok = ok
    return trips


CLIP = 200        # prefix length of the superseded review-1 shown rule (map_shown, kept for tests and shown_check.py
                  # only). Not WMTM's display limit: 65cb77a prints 250-600 characters a line, MEMGEN_SPEC.md s1
START = 100       # a shortened item is matched to a record only if it has at least this many characters


def norm(s):
    return " ".join(s.split())


def line(rec):
    """The exact item content the provider writes for a record (omega_collapse/memgoal/wmtm_memory.py _line)."""
    return f"[round {rec['round']}] {rec['speaker']}: {rec['text']}"


def esc(s):
    """WMTM stores some contents escaped (wmtm/journal.py, 65cb77a: backslash, then double quote)."""
    return s.replace("\\", "\\\\").replace('"', '\\"')


def forms(rec):
    """(whole-item forms, clipped forms) of a record, whitespace normalised; clipped = the first CLIP characters, used
    only by the superseded map_shown. Each form comes raw and WMTM-escaped, as the provider's line and as the bare text
    (an agent's own turn is also held as the bare assistant text)."""
    out = [line(rec), esc(line(rec)), rec["text"], esc(rec["text"])]
    return {norm(s) for s in out}, {norm(s[:CLIP]) for s in out}


def tables(recs):
    """full: whole form -> records; clipped: shown form -> records; full['', i] -> record i's whole forms (for items
    that WMTM stored shortened, e.g. own turns cut to 600 characters)."""
    full, clipped = {}, {}
    for i, r in enumerate(recs):
        f, c = forms(r)
        full[("", i)] = f
        for k in f:
            full.setdefault(k, []).append(i)
            full.setdefault(("", "start", k[:START]), []).append(i)
        for k in c:
            clipped.setdefault(k, []).append(i)
    return full, clipped


def assign_items(items, full):
    """One-to-one: each held item -> at most one record (its whole content equals the record's line). A record line that
    occurs twice is given to two items in transcript order, never one item to two records. Returns, per item, its
    record number or None (an item that is no transcript record)."""
    used, out = set(), []
    for c in items:
        n = norm(c)
        i = next((i for i in full.get(n, []) if i not in used), None)
        if i is None and len(n) >= START:       # a shortened item (WMTM keeps 600 characters of a prompt): a record
            i = next((i for i in full.get(("", "start", n[:START]), []) if i not in used   # whose form starts with it
                      and any(f.startswith(n) for f in full[("", i)])), None)
        if i is not None:
            used.add(i)
        out.append(i)
    return out


def map_items(items, full):
    """assign_items as (records, unmapped item count)."""
    a = assign_items(items, full)
    return {i for i in a if i is not None}, sum(i is None for i in a)


def planted_resident(items, assign, codes):
    """Planted records resident by their code word (MEMGEN_SPEC.md s1, correction of 12-24), each held item used for at
    most one record: planted record i is resident if its own mapped item holds its code word; otherwise if an item
    mapped to NO record (e.g. a MemoryCluster item) holds it, each such item counting for at most one planted record,
    taken in transcript order; an item mapped to another record never counts. (The first version counted i when its
    code word was anywhere in the held text, so an item quoting the code counted for two records.)"""
    own = {r: k for k, r in enumerate(assign) if r is not None}
    res = {i for i, code in codes.items() if i in own and code in items[own[i]]}
    free = [k for k, r in enumerate(assign) if r is None]
    for i in sorted(codes):
        if i not in res:
            k = next((k for k in free if codes[i] in items[k]), None)
            if k is not None:
                free.remove(k)
                res.add(i)
    return res


def read_resident(items, full, codes):
    """(resident, unmapped) of one read. codes: planted record -> its code word. Unplanted records by assign_items;
    planted ones by planted_resident only. Every resident record has its own item, so |resident| <= len(items)."""
    assign = assign_items(items, full)
    resident = {i for i in assign if i is not None} - set(codes)
    return resident | planted_resident(items, assign, codes), sum(i is None for i in assign)


def map_shown(ctx, clipped, resident):
    """One-to-one: records whose first CLIP characters are in the context text (the
    superseded review-1 rule; replay() uses map_shown_lines). If k records share
    that form and it occurs m times, min(k, m) of them count, held ones first, then in transcript order."""
    flat, out = norm(ctx), set()
    for k, ids in clipped.items():
        m = flat.count(k)
        if m:
            out.update(sorted(ids, key=lambda i: (i not in resident, i))[:m])
    return out      # a record found by both its raw and escaped form is one record (a set)


ELL = "\u2026"     # WMTM context.py _clip: plain = first n-1 characters + "…"; long = head + " … " + window [+ "…"]
_TAG = re.compile(r"^\s+\[(?!recent focus\])[^\]]*\] (.*)$")   # not the "[recent focus] high attention, …" label line


def ctx_lines(ctx):
    """The item contents shown in a context text: every indented line that starts with a bracketed tag (evidence
    lines and recent-focus lines alike), with the tag removed."""
    return [m.group(1) for m in (_TAG.match(s) for s in str(ctx).splitlines()) if m]


def line_fits(content, whole):
    """Does a shown line fit a record form (whitespace-normalised)? Equal; or the line ends in an ellipsis and its full
    visible prefix starts the form; or it is head + " … " + window[+ "…"] with the form starting with head and holding
    window after it; or it is an item WMTM stored shortened (at least START characters, no ellipsis) that starts the
    form, as map_items accepts for resident items. Tried as printed and with \' read as '."""
    n = norm(content)
    for c in {n, n.replace("\\'", "'")}:   # WMTM's display may also escape apostrophes (\'), which esc() does not
        if c == whole:
            return True
        if c.endswith(ELL) and whole.startswith(c[:-1].rstrip()):
            return True
        head, mid, win = c.partition(" " + ELL + " ")
        if mid and win:
            win = win[:-1] if win.endswith(ELL) else win
            if whole.startswith(head) and win in whole[len(head):]:
                return True
        elif len(c) >= START and whole.startswith(c):   # an item WMTM stored shortened, shown whole (no ellipsis)
            return True
    return False


def map_shown_lines(ctx, recs_forms, upto):
    """Shown records, one line -> at most one record: a line counts only if exactly one record before turn upto fits
    it (any of its raw/escaped, line/bare forms). Returns (shown, ambiguous lines, unmatched lines)."""
    shown, amb, unm = set(), 0, 0
    for content in ctx_lines(ctx):
        fit = [i for i in range(upto) if any(line_fits(content, f) for f in recs_forms[i])]
        if len(fit) == 1:
            shown.add(fit[0])
        elif fit:
            amb += 1
        else:
            unm += 1
    return shown, amb, unm


MODERATOR = "MODERATOR"      # tools/memgen/plan.MODERATOR: heard by every agent, never an agent


def replay(recs, plants=None, topic=""):
    from omega_collapse.memgoal.wmtm_memory import WMTMMemory
    import tempfile
    trips = count_budget_trips()
    agents = sorted({r["speaker"] for r in recs} - {MODERATOR})
    codes = {p["item"]: p["code"] for p in (plants or [])}
    full, clipped = tables(recs)
    rforms = [full[("", i)] for i in range(len(recs))]
    pos = {id(r): i for i, r in enumerate(recs)}
    mem = WMTMMemory(Path(tempfile.mkdtemp(prefix="memgen_replay_")), agents)
    seen, last, log = set(), None, []

    for t, rec in enumerate(recs):
        rnd, spk, mv = int(rec["round"]), rec["speaker"], rec.get("move") or {}
        if spk != MODERATOR and (rnd, spk) not in seen:
            seen.add((rnd, spk))
            q = mv.get("task") or last or topic
            ctx = mem.context_for(spk, q, hide_round=rnd) if mv.get("hide_current_round") else mem.context_for(spk, q)
            ctx = ctx if isinstance(ctx, str) else ""
            held = {pos[id(u)] for u in mem._pending[spk]}
            items = [c for c, _ in mem.items(spk)]
            resident, unmapped = read_resident(items, full, codes)
            shown, amb, unm = map_shown_lines(ctx, rforms, t)
            for i, code in codes.items():          # planted records: only the code word itself counts
                shown.discard(i)
                if code in ctx:
                    shown.add(i)
            log.append({"agent": spk, "round": rnd, "turn": t, "heard": [i for i in range(t) if i not in held],
                        "resident": sorted(resident), "shown": sorted(shown), "n_items": len(items),
                        "unmapped_items": unmapped, "ambiguous_lines": amb, "unmatched_lines": unm})
        for a in agents:
            mem.observe(a, rec)
        last = rec["text"]
    mem.close()
    return {"agents": agents, "n_records": len(recs), "budget_trips": trips[0], "valid": trips[0] == 0,
            "wmtm_env": {k: v for k, v in sorted(os.environ.items()) if k.startswith("WMTM_") and k != "WMTM_PATH"},
            "reads": log}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--transcript", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--plants", default=None)
    ap.add_argument("--max-records", type=int, default=0)
    ap.add_argument("--generated", action="store_true", help="plants already in the transcript: no overlay")
    a = ap.parse_args()
    if a.generated and not a.plants:
        sys.exit("refused: --generated needs --plants")
    if os.environ.get("PYTHONHASHSEED") != "0":
        sys.exit("refused: PYTHONHASHSEED must be 0")
    os.environ.setdefault("OMEGA_ALLOW_WMTM_DRIFT", "1")
    wpath = os.environ.get("WMTM_PATH")
    if not wpath:
        sys.exit("refused: set WMTM_PATH to the WMTM checkout")
    sys.path[:0] = [str(HERE), wpath]
    install_clock()
    tp = Path(a.transcript)
    recs = [json.loads(line) for line in tp.open(encoding="utf-8") if line.strip()]
    if a.max_records:
        recs = recs[:a.max_records]
    plants = None
    if a.plants and a.generated:
        plants = json.loads(Path(a.plants).read_text())
        if any(p["callback"] >= len(recs) or p["item"] >= len(recs) for p in plants):
            sys.exit("refused: a plant lies beyond the replayed records (--max-records cuts a planned pair)")
    elif a.plants:
        from tools.memgen.plant import overlay
        plants = [p for p in json.loads(Path(a.plants).read_text()) if p["callback"] < len(recs) - 8]
        recs = overlay(recs, plants)
    fl = tp.parent / "flags.json"
    topic = json.loads(fl.read_text()).get("topic", "") if fl.exists() else ""
    res = replay(recs, plants, topic)
    if a.generated:                     # only then: overlay and plain replays keep their output bytes
        res["plants_mode"] = "generated"
    res.update(transcript_sha256=hashlib.sha256(tp.read_bytes()).hexdigest(), plants=plants,
               plants_sha256=hashlib.sha256(Path(a.plants).read_bytes()).hexdigest() if a.plants else None)
    Path(a.out).write_text(json.dumps(res, sort_keys=True))
    print("reads", len(res["reads"]), "budget_trips", res["budget_trips"], "valid", res["valid"])


if __name__ == "__main__":
    main()
