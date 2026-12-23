"""F1 candidate need sensors (docs/SENSOR_CHECK_PLAN.md, section 1). Exploratory; authorizes nothing.

Pure functions over one agent's working memory. Each returns a deficit in [0, 1]; high = the need is unmet.
Similarity is graded (idf-weighted cosine of token sets), never a yes/no link, and each need is an average over
several items whose weights fade with age, so one more item shifts the level instead of flipping it.
The caller supplies token sets made with WMTM's own RecallBridge._tokenize, so this file doesn't depend on wmtm.
"""
from __future__ import annotations

import math
import random
from collections import Counter
from dataclasses import dataclass, replace

PRIOR = 0.5        # closure's level when nothing is open
PRIOR_W = 0.5      # weight of that prior, in units of one fresh open item


@dataclass(frozen=True)
class Item:
    iid: str
    speaker: str
    rnd: int                 # round in which it was said
    turn: int                # position in the transcript; orders items within a round
    sti: float
    toks: frozenset
    is_open: bool = False    # holds a question or an objection (wmtm g1_sensors.open_atoms)


def idf(items):
    df = Counter(t for i in items for t in i.toks)
    n = len(items)
    return {t: math.log(1 + n / c) for t, c in df.items()}


def _mass(toks, w):
    return sum(w[t] ** 2 for t in toks)


def cos(a, b, w):
    na, nb = _mass(a, w), _mass(b, w)
    return _mass(a & b, w) / math.sqrt(na * nb) if na > 0 and nb > 0 else 0.0


def contain(a, b, w):
    """Share of a's weighted tokens that b also has."""
    na = _mass(a, w)
    return _mass(a & b, w) / na if na > 0 else 0.0


def _fade(items, now, half):
    return [(i, 0.5 ** (max(now - i.rnd, 0) / half)) for i in items]


def _salient(pairs, items):
    """The b candidates: weight x STI as a share of the highest resident STI (all equal if no STI is positive)."""
    top = max((i.sti for i in items), default=0.0)
    return [(i, f * max(i.sti, 0.0) / top) for i, f in pairs] if top > 0 else pairs


def _own(items, agent):
    return sorted((i for i in items if i.speaker == agent), key=lambda i: (i.turn, i.iid))


def _avg(pairs, empty):
    tot = sum(w for _, w in pairs)
    return min(1.0, max(0.0, sum(v * w for v, w in pairs) / tot)) if tot > 0 else empty


def _older(items, x):
    return [o for o in items if o.turn < x.turn]


def novelty_a(items, agent, now, half):
    """N-a: how close each own item is to its nearest older item."""
    w = idf(items)
    return _avg([(max((cos(x.toks, o.toks, w) for o in _older(items, x)), default=0.0), f)
                 for x, f in _fade(_own(items, agent), now, half)], 1.0)


def novelty_b(items, agent, now, half):
    """N-b: how worn each own item's words are: a word already in c older items counts c / (1 + c), idf-weighted.
    It doesn't fill up with message length, as a plain "seen before or not" share does."""
    w, out = idf(items), []
    for x, f in _salient(_fade(_own(items, agent), now, half), items):
        c = Counter(t for o in _older(items, x) for t in o.toks & x.toks)
        m = _mass(x.toks, w)
        out.append((sum(w[t] ** 2 * n / (1 + n) for t, n in c.items()) / m if m > 0 else 1.0, f))
    return _avg(out, 1.0)


def relatedness_a(items, agent, now, half):
    """R-a: 1 - mean closeness of each own item to its two nearest older items (the move names two)."""
    w, out = idf(items), []
    for x, f in _fade(_own(items, agent), now, half):
        c = sorted((cos(x.toks, o.toks, w) for o in _older(items, x)), reverse=True)[:2]
        out.append((1 - sum(c) / 2, f))
    return _avg(out, 1.0)


def relatedness_b(items, agent, now, half):
    """R-b: 1 - how well each own item bridges two older items that are unlike each other."""
    w, out, far = idf(items), [], {}
    for x, f in _salient(_fade(_own(items, agent), now, half), items):
        old = [(o, contain(o.toks, x.toks, w)) for o in _older(items, x)]
        best = 0.0
        for i, (p, cp) in enumerate(old):
            for q, cq in old[:i]:
                if cp * cq > best * best:            # otherwise this pair can't win
                    k = (p.iid, q.iid)
                    if k not in far:
                        far[k] = 1 - cos(p.toks, q.toks, w)
                    best = max(best, math.sqrt(cp * cq) * far[k])
        out.append((1 - best, f))
    return _avg(out, 1.0)


def _replies(items, x):
    """Others' items of the next round: the first ones said with x in view (the harness hides the current round)."""
    return [o for o in items if o.speaker != x.speaker and o.rnd == x.rnd + 1]


def _replied(items, agent, now):
    return [x for x in _own(items, agent) if x.rnd <= now - 2]    # the others have had their round to reply


def uptake_a(items, agent, now, half):
    """U-a: 1 - closeness of the nearest reply, over own items the others could already reply to."""
    w = idf(items)
    return _avg([(1 - max((cos(x.toks, o.toks, w) for o in _replies(items, x)), default=0.0), f)
                 for x, f in _fade(_replied(items, agent, now), now, half)], 1.0)


def uptake_b(items, agent, now, half):
    """U-b: 1 - mean share of the own item's weighted words that each reply repeats."""
    w = idf(items)
    return _avg([(1 - _avg([(contain(x.toks, o.toks, w), 1.0) for o in _replies(items, x)], 0.0), f)
                 for x, f in _salient(_fade(_replied(items, agent, now), now, half), items)], 1.0)


def _closure(items, now, half, answered, weigh=lambda p, items: p):
    w = idf(items)
    p = [(1 - answered(x, [o for o in items if o.speaker != x.speaker and o.turn > x.turn], w), f)
         for x, f in weigh(_fade([i for i in items if i.is_open], now, half), items)]
    return _avg(p + [(PRIOR, PRIOR_W)], PRIOR)


def closure_a(items, agent, now, half):
    """C-a: 1 - closeness of the nearest later item by another speaker, over open items."""
    return _closure(items, now, half, lambda x, o, w: max((cos(x.toks, i.toks, w) for i in o), default=0.0))


def closure_b(items, agent, now, half):
    """C-b: 1 - share of the open item's weighted words that one later item by another speaker covers."""
    return _closure(items, now, half, lambda x, o, w: max((contain(x.toks, i.toks, w) for i in o), default=0.0),
                    _salient)


CANDIDATES = {"novelty": {"N-a": novelty_a, "N-b": novelty_b},
              "relatedness": {"R-a": relatedness_a, "R-b": relatedness_b},
              "uptake": {"U-a": uptake_a, "U-b": uptake_b},
              "closure": {"C-a": closure_a, "C-b": closure_b}}
LAG = {"novelty": 1, "relatedness": 1, "uptake": 2, "closure": 1}   # own reads from "before" to "after"
GRID = {"half": (1, 2, 4)}      # the only tuned constant: rounds until an item's weight halves


def twin_tokens(toks_by_id: dict, seed: int = 0) -> dict:
    """The twin's words: every item keeps its number of tokens, but they are drawn at random from the run's own words,
    in proportion to how many items use them. Times, speakers, STI, lengths and open marks stay as they were."""
    pool = sorted(t for s in toks_by_id.values() for t in s)
    out = {}
    for iid in sorted(toks_by_id):
        rng, got, n = random.Random(f"{seed}:{iid}"), set(), len(toks_by_id[iid])
        while len(got) < n:
            got.add(rng.choice(pool))
        out[iid] = frozenset(got)
    return out


def as_twin(items, twin):
    return [replace(i, toks=twin[i.iid]) for i in items]
