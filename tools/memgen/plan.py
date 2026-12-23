"""Plan files for planted fact/callback pairs in GENERATED conversations (docs/MEMGEN_SPEC.md section 7).

A plan file (JSON) is written per run before generation by the holder of the set:

    {"agents": 3,                       # optional; when present it must equal the run's --agents
     "pairs": [{"code": "ZQ" + 6 capital letters,
                "fact": "<the fact sentence holding the code word>",
                "callback": "<the moderator's question about it, sharing no content word with the fact>",
                "speaker": 0,           # the fact's speaker: 0-based index into the run's agents in creation order
                "r_i": 44,              # round of the fact (that speaker's main turn)
                "r_c": 119}, ...]}      # round of the callback (a MODERATOR record at the end of that round)

check(plan, agents, ...) returns the problems that refuse a plan; omega_harness.s1_run --plan refuses to start a run
whose plan has any. tools/memgen/check_plan.py is the command-line form. No message, fact, callback or topic text is
ever put into a problem string: problems name the pair (its index) and the rule only, so the check can run on a
sealed plan and its output can be posted.

Rules (each is section 7's, made exact here):
- code: ZQ + 6 capital letters, distinct across pairs, in the fact exactly once, in no callback and in no other
  pair's text;
- fact: one sentence, ending with ".", with no ". " inside it (an abbreviation such as "e.g. " would end WMTM's head
  early) and no line break; on the record line "[round R] SPEAKER: <fact> ..." as WMTM stores it, the code word must be
  inside the head WMTM prints in every form of a shown line (tools/memgen/plant.py in_head, copied from WMTM 65cb77a's
  _clip). The check uses the fact's own round and a 5-letter speaker name (the vendored runner's names);
- no shared content word: lowercased words of 4+ letters, stop words (STOP) and the code word removed;
- gap: (r_c - r_i) * agents >= MIN_RECORDS (80). Every round holds at least one main turn per agent and the MODERATOR
  record closes round r_c, so at least that many records lie between the fact and its callback. The harness counts
  the real records again when it writes the callback and refuses the run below 80;
- rounds: lo <= r_i < r_c <= hi (section 7: 40-190 in 200-round runs); hi <= rounds - 2 when the run's rounds are
  given, so every callback has two later reads of every agent;
- spread ("pairs spread evenly over rounds 40-190"), for any number K of pairs: no two facts share a round and no two
  callbacks share a round (a fact and a callback may: the callback closes its round after every main turn); and no
  stretch of W = ceil((hi + 1 - lo) / K) consecutive rounds of [lo, hi] is without a fact or a callback. W is twice
  the spacing of 2K evenly placed events, so both even layouts pass: even_rounds (facts in the first half, callbacks
  in the second) and sizing_rounds (docs/MEMGEN_SEALED_SIZE.md s4: 12 pairs, facts every 10 rounds in 40-150,
  callbacks 40 rounds later); bunched facts or callbacks leave a stretch empty. (Until the 12-pair sizing this rule
  was "2K equal bins of [lo, hi], one event in each", which refuses the sizing layout: 40-80 holds facts only, 10
  rounds apart, wider than a bin.)
"""
from __future__ import annotations

import json
import math
import re

MODERATOR = "MODERATOR"          # the speaker of a callback record (heard by every agent, never an agent itself)
MIN_RECORDS = 80                 # records between a fact and its callback (section 7)
LO, HI = 40, 190                 # section 7's round range for 200-round runs
CODE = re.compile(r"^ZQ[A-Z]{6}$")
CODE_ANY = re.compile(r"ZQ[A-Z]{6}")
FACT_PREFIX_NAME = "XXXXX"       # a 5-letter speaker name, as the vendored runner draws them (runner.py: k=5)

# Common English function words of 4+ letters. Content words are what is left.
STOP = frozenset("""
about above after again against also although among another anyone anything around because been before being below
between both cannot could does doing done down during each either else even ever every from further have having here
hers herself himself into itself just least less made make many might more most much must myself neither never none
nothing once only other others ought ours ourselves over same shall should since some something such than that their
theirs them themselves then there these they this those though through thus till under until upon very want wants
were what whatever when where whether which while whom whose will with within without would your yours yourself
yourselves goes going gone said says tell told like well back still onto
""".split())


def content_words(text, drop=()):
    """Lowercased words of 4+ letters, stop words and the words in drop removed."""
    drop = {d.lower() for d in drop}
    return {w for w in re.findall(r"[a-z]+", str(text).lower()) if len(w) >= 4 and w not in STOP and w not in drop}


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def fact_in_head(fact, code, rnd):
    """Is the code word inside WMTM's head on the fact's record line? The fact starts the message and more text
    follows it (a message is never the fact alone in the generated sets; with nothing after it the line has no '. ')."""
    from tools.memgen.plant import in_head
    rec = {"round": rnd, "speaker": FACT_PREFIX_NAME, "text": fact + " " + "Then the agent goes on."}
    return in_head(rec, code)


REQUIRED = {"code": str, "fact": str, "callback": str, "speaker": int, "r_i": int, "r_c": int}


def check(plan, agents, lo=LO, hi=HI, rounds=None):
    """Problems that refuse a plan (empty list = accepted). agents = the run's agent count."""
    probs = []
    if not isinstance(plan, dict) or not isinstance(plan.get("pairs"), list) or not plan["pairs"]:
        return ["plan: needs a non-empty list 'pairs'"]
    if plan.get("agents") is not None and plan["agents"] != agents:
        probs.append(f"plan: written for {plan['agents']} agents, the run has {agents}")
    if not lo < hi:
        probs.append(f"range: lo {lo} must be below hi {hi}")
    if rounds is not None and hi > rounds - 2:
        probs.append(f"range: hi {hi} leaves no two later rounds in a {rounds}-round run (needs hi <= {rounds - 2})")
    pairs = plan["pairs"]
    typed = True
    for k, p in enumerate(pairs):
        bad = [f for f, t in REQUIRED.items() if not isinstance(p, dict) or not isinstance(p.get(f), t)
               or isinstance(p.get(f), bool)]
        if bad:
            probs.append(f"pair {k}: missing or wrong type: {', '.join(bad)}")
            typed = False
            continue
        code, fact, cb = p["code"], p["fact"], p["callback"]
        if not CODE.match(code):
            probs.append(f"pair {k}: code word is not ZQ + 6 capital letters")
        if fact.count(code) != 1:
            probs.append(f"pair {k}: the fact holds its code word {fact.count(code)} times (needs exactly 1)")
        if code.lower() in cb.lower() or CODE_ANY.search(cb):
            probs.append(f"pair {k}: the callback holds a code word")
        if not 0 <= p["speaker"] < agents:
            probs.append(f"pair {k}: speaker index {p['speaker']} outside 0..{agents - 1}")
        if fact.strip() != fact or "\n" in fact:
            probs.append(f"pair {k}: the fact has leading/trailing space or a line break")
        if not fact.strip().endswith("."):
            probs.append(f"pair {k}: the fact does not end with a period (one sentence)")
        if ". " in fact.strip():
            probs.append(f"pair {k}: the fact has an inner '. ' (one sentence, no abbreviation such as 'e.g. ')")
        if fact.count(code) == 1 and not fact_in_head(fact, code, p["r_i"]):
            probs.append(f"pair {k}: code word outside the head WMTM shows (MEMGEN_SPEC.md s1/s7, plant.in_head)")
        shared = content_words(fact, drop=(code,)) & content_words(cb, drop=(code,))
        if shared:
            probs.append(f"pair {k}: fact and callback share {len(shared)} content word(s)")
        if not p["r_i"] < p["r_c"]:
            probs.append(f"pair {k}: r_i {p['r_i']} is not before r_c {p['r_c']}")
        elif (p["r_c"] - p["r_i"]) * agents < MIN_RECORDS:
            probs.append(f"pair {k}: gap too short: {p['r_c'] - p['r_i']} rounds x {agents} agents < {MIN_RECORDS} "
                         f"records (needs at least {math.ceil(MIN_RECORDS / agents)} rounds)")
        for r in ("r_i", "r_c"):
            if not lo <= p[r] <= hi:
                probs.append(f"pair {k}: {r} {p[r]} outside rounds {lo}-{hi}")
    if not typed:
        return probs
    codes = [p["code"] for p in pairs]
    if len(set(codes)) != len(codes):
        probs.append("plan: code words are not distinct")
    for k, p in enumerate(pairs):              # a code word in another pair's text would plant it twice
        for j, q in enumerate(pairs):
            if j != k and (p["code"] in q["fact"] or p["code"] in q["callback"]):
                probs.append(f"pair {k}: its code word occurs in pair {j}'s text")
    return probs + spread_problems(pairs, lo, hi)


def events(pairs):
    return sorted([p["r_i"] for p in pairs] + [p["r_c"] for p in pairs])


def spread_problems(pairs, lo=LO, hi=HI):
    """No two facts (no two callbacks) in one round; no W consecutive rounds of [lo, hi] without a fact or a callback,
    W = ceil((hi + 1 - lo) / K) for K pairs. Problems name rounds and counts only."""
    probs = []
    for key, what in (("r_i", "facts"), ("r_c", "callbacks")):
        rs = [p[key] for p in pairs]
        dup = sorted({r for r in rs if rs.count(r) > 1})
        if dup:
            probs.append(f"spread: two or more {what} in round(s) {dup}")
    if lo >= hi:
        return probs
    w = math.ceil((hi + 1 - lo) / len(pairs))
    ev = sorted({r for r in events(pairs) if lo <= r <= hi})
    empty = []                                   # stretches (first, last) of >= w rounds holding no event
    for a, b in zip([lo - 1] + ev, ev + [hi + 1]):
        if b - a - 1 >= w:
            empty.append((a + 1, b - 1))
    if empty:
        probs.append(f"spread: {len(pairs)} pairs over rounds {lo}-{hi} allow at most {w - 1} rounds without a fact "
                     f"or callback; none in rounds " + ", ".join(f"{a}-{b}" for a, b in empty))
    return probs


def even_rounds(k, agents, lo=LO, hi=HI):
    """A layout that passes the gap and spread rules: K facts in the first K bins, K callbacks in the last K, each at
    its bin's centre (pair j: fact in bin j, callback in bin K + j). Returns [(r_i, r_c)]."""
    width = (hi + 1 - lo) / (2 * k)
    centre = [int(lo + width * (b + 0.5)) for b in range(2 * k)]
    out = [(centre[j], centre[k + j]) for j in range(k)]
    for ri, rc in out:
        if (rc - ri) * agents < MIN_RECORDS:
            raise ValueError(f"rounds {lo}-{hi} are too few for {k} pairs with {agents} agents")
    return out


def sizing_rounds(k=12, first=LO, step=10, gap=40):
    """The layout of docs/MEMGEN_SEALED_SIZE.md s4 for 200-round runs: fact j in round first + step * j, its callback
    gap rounds later (12 pairs: facts 40-150, callbacks 80-190; gap 40 rounds = 80 records with 2 agents, the binding
    group). Returns [(r_i, r_c)]."""
    return [(first + step * j, first + step * j + gap) for j in range(k)]


def plants_from_transcript(recs, plan, agents):
    """Plants for measure (b) (tools/memgen/measures.callbacks) from a GENERATED transcript, no overlay: item = the
    record of the fact's speaker in round r_i that starts with the fact, callback = the MODERATOR record of round r_c
    holding the callback text; one plant per agent other than the fact's speaker. agents = the run's agent names in
    creation order (the plan's speaker indexes into it). Raises if a planned record is missing."""
    out = []
    for k, p in enumerate(plan["pairs"]):
        spk = agents[p["speaker"]]
        item = next((t for t, r in enumerate(recs) if r["round"] == p["r_i"] and r["speaker"] == spk
                     and r["text"].lstrip().startswith(p["fact"])), None)
        cb = next((t for t, r in enumerate(recs) if r["round"] == p["r_c"] and r["speaker"] == MODERATOR
                   and r["text"] == p["callback"]), None)
        if item is None or cb is None:
            raise ValueError(f"pair {k}: planted {'fact' if item is None else 'callback'} record not in the transcript")
        for a in agents:
            if a != spk:
                out.append({"agent": a, "item": item, "callback": cb, "code": p["code"], "pair": k})
    return out
