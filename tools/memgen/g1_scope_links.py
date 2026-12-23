"""Pooled link rates, open-item shares and how often each need moves, for the G1 rows 1 and 3 scope check.

python tools/memgen/g1_scope_links.py --wmtm WMTM_CHECKOUT --scratch REPLAY_DIR --out OUT.json
REPLAY_DIR holds <name>.jsonl (g1b replay), needs_<name>.jsonl (needs per turn) and a3_w0/transcript.jsonl.
Everything is pooled over all moves; the move kind is never read here.
"""
import argparse
import importlib.util
import json
import random
import re
import statistics as st
import sys
from pathlib import Path

LINKS = ("a2_w0", "a3_w0", "a2_w20", "a3_w20")
MOVES = ("a2_w0", "a3_w0", "a5_w0", "a2_w20", "a3_w20", "a5_w20", "off_a2_w0", "off_a3_w0", "off_a3_w20")
THETAS = (.02, .10, .30)


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def link_stats(c, path, pairs=4000, first=20):
    m = c.m
    content, rows = c.load(str(path))
    cache, opened, own = {}, [], []
    for r in rows:
        if r["cycle"] < first:
            continue
        items = c.snaps(r, content, cache)
        k, _ = m.CONST["closure"]
        opened.append(sum(1 for i in m._recent(items, r["cycle"], k) if i.rnd is not None and m.g1.open_atoms(i.text)))
        own.append(len(m._recent(items, r["cycle"], 5, r["agent"])))
    its = [x for x in cache.values() if x.rnd is not None]
    rng = random.Random(0)
    sample = [rng.sample(its, 2) for _ in range(pairs)]
    return {"reads": len(opened), "open_items_median": st.median(opened),
            "reads_with_no_open_item": round(opened.count(0) / len(opened), 3),
            "own_items_median": st.median(own), "reads_with_no_own_item": round(own.count(0) / len(own), 3),
            "pair_link_rate": {str(t): round(sum(bool(m.link(a, b, t)) for a, b in sample) / pairs, 4) for t in THETAS},
            "tokens_per_item_median": st.median(len(i.toks) for i in its)}


def first_sentences(text, n=20):
    out = []
    for s in re.split(r"(?<=[.!?])\s+|\n+", text):
        out += s.split()
        if len(out) >= n:
            break
    return " ".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--wmtm", required=True, type=Path)
    ap.add_argument("--scratch", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    a = ap.parse_args()
    sys.path.insert(0, str(a.wmtm))
    c = load("c", a.wmtm / "tools/g1b_calibrate.py")
    an = load("an", a.wmtm / "tools/g1_analyze.py")
    g = load("g1_sensors", a.wmtm / "tools/g1_sensors.py")
    res = {"links": {n: link_stats(c, a.scratch / f"{n}.jsonl") for n in LINKS}, "share_of_turns_need_moves": {}}
    for n in MOVES:
        d = an.deltas([str(a.scratch / f"needs_{n}.jsonl")])
        res["share_of_turns_need_moves"][n] = {k: round(sum(abs(x[k]) > 1e-9 for x in d) / len(d), 3) for k in an.NEEDS}
    texts = [json.loads(l)["text"] for l in open(a.scratch / "a3_w0/transcript.jsonl")]
    cuts = {"full": lambda t: t, "first_20_words": lambda t: " ".join(t.split()[:20]),
            "sentences_to_20_words": first_sentences, "last_20_words": lambda t: " ".join(t.split()[-20:])}
    res["messages_with_open_item"] = {k: round(sum(bool(g.open_atoms(f(t))) for t in texts) / len(texts), 3) for k, f in cuts.items()}
    a.out.write_text(json.dumps(res, indent=1, sort_keys=True) + "\n")
    print(a.out.read_text())


if __name__ == "__main__":
    main()
