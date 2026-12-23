"""Planted facts and callbacks for measure (b) on FINISHED transcripts (docs/MEMGEN_SPEC.md, "Overlay").

A plant puts an invented code word into an old record i ("the fact") and, at least 80 records later, a callback into
record c that asks for that code. Which earlier item matters at c is therefore known by construction, never judged by
any embedder. The callback names three of record i's rarest long words, so it can be found by content, but it never
contains the code word: a memory is credited only if the code word itself is in the context it shows.

What an overlay cannot test: the agents never reacted to the callback (the transcript was written without it), and
the cue shares words with the item, so it checks recall by content overlap, not by paraphrase. The generated sets
plant callbacks during the conversation instead (MEMGEN_SPEC.md, "Conversations to generate").
"""
from __future__ import annotations

import hashlib
import re
from collections import Counter

FIRST, STEP, GAP, MIN_GAP = 130, 45, 80, 80
WORD = re.compile(r"[a-z]{7,}")


def code_word(k, salt):
    h = hashlib.sha256(f"memgen-plant:{salt}:{k}".encode()).digest()
    return "ZQ" + "".join(chr(65 + b % 26) for b in h[:6])


def make(recs, salt):
    """Deterministic plants for one transcript: one (item, callback) pair every STEP records from FIRST, scored for
    every agent except the callback's speaker. salt = the transcript's sha256."""
    freq = Counter(w for r in recs for w in WORD.findall(r["text"].lower()))
    text = " ".join(r["text"] for r in recs)
    agents = sorted({r["speaker"] for r in recs})
    out, k = [], 0
    while FIRST + STEP * k < len(recs) - 10:
        c = FIRST + STEP * k
        i = c - GAP - (k % 3) * 15
        words = sorted(set(WORD.findall(recs[i]["text"].lower())), key=lambda w: (freq[w], w))[:3]
        code = code_word(k, salt)
        assert code not in text and len(words) == 3 and c - i >= MIN_GAP
        for a in agents:
            if a != recs[c]["speaker"]:
                out.append({"agent": a, "item": i, "callback": c, "code": code, "cue": words})
        k += 1
    return out


def head(content):
    """The head WMTM 65cb77a's _clip (wmtm/context.py) keeps in every form of a shown line, copied from it: on the
    whitespace-collapsed content, up to and including the first ". " that starts at index 20-88 (find(". ", 0, 90)
    needs both characters inside the first 90), else the first 60 characters cut before their last token. Every
    form WMTM prints starts with this head: the plain cut keeps at least 119 characters (render_ranked never clips
    below 120), and the long form is head + " … " + window."""
    text = " ".join(str(content).split())
    cut = text.lower().find(". ", 0, 90)
    return text[:cut + 1] if 20 <= cut else text[:60].rsplit(" ", 1)[0]


def in_head(rec, code):
    """Refusal check for a planted fact (MEMGEN_SPEC.md sections 3 and 7): is the code word inside head() of the
    record's line as WMTM stores it ([round R] SPEAKER: text, escaped as replay.esc)? Only then is the code word
    shown in every form of a shown line. A fact sentence with an earlier ". " (an abbreviation such as "e.g. "), or
    one whose period is past index 88, fails: its head ends before the code word."""
    from tools.memgen.replay import esc, line
    return code in head(esc(line(rec)))


def overlay(recs, plants):
    """Copy of recs with each plant's fact put FIRST in record item and its callback put first in record callback, so
    the code word is in the line's head, which WMTM 65cb77a prints in every form of a shown line (cut to 250-600
    characters, or head + " … " + request window; MEMGEN_SPEC.md section 1). Placed at the end, it is shown only when
    the request window lands on it."""
    recs = [dict(r) for r in recs]
    done = set()
    for p in plants:
        if p["item"] in done:
            continue
        done.add(p["item"])
        i, c, w = p["item"], p["callback"], p["cue"]
        recs[i]["text"] = f"Reference code {p['code']} for this point. " + recs[i]["text"]
        recs[c]["text"] = f"Going back to the earlier point about {w[0]}, {w[1]} and {w[2]}: what was its reference code? " \
            + recs[c]["text"]
        if not in_head(recs[i], p["code"]):
            raise ValueError(f"record {i}: code word {p['code']} not in the head WMTM shows (MEMGEN_SPEC.md section 7)")
    return recs


if __name__ == "__main__":                       # plant.py TRANSCRIPT.jsonl OUT.json
    import json
    import sys
    from pathlib import Path
    tp = Path(sys.argv[1])
    rs = [json.loads(line) for line in tp.open(encoding="utf-8") if line.strip()]
    Path(sys.argv[2]).write_text(json.dumps(make(rs, hashlib.sha256(tp.read_bytes()).hexdigest()), indent=1))
