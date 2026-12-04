"""Blind pairwise quality / idea judge (scoping-design-v2.md s2 "Quality").

- Excerpts: one 10-round late-window slice of a run; speaker names are
  replaced by "Speaker 1..k" (also inside the text), arm/move metadata is
  dropped, rounds are renumbered 1..10, so nothing identifies the arm.
- Pairwise: two excerpts from different arms (same topic, same window)
  in a seeded random order; by default each pair is judged in both orders
  (position-bias control) and the two verdicts are averaged.
- The judge returns strict JSON: coherence 1-5, interesting 1-5 and the
  list of distinct, relevant, testable ideas for each excerpt, plus which
  excerpt is more interesting. Any other reply is refused (no silent zeros).
- quality = mean(coherence, interesting), on the 1-5 scale used by the GO
  rule's non-inferiority margin (0.3).
- Calibration: build a blinded 50-excerpt set for a human, then report
  quadratic-weighted Cohen's kappa judge-vs-human per scale.
The LLM is injected (callable prompt -> str), so tests need no API.
Judge family must differ from the agents' (agents: gpt-4o-mini).
"""
from __future__ import annotations

import json
import random
import re
from dataclasses import dataclass
from typing import Callable, Dict, List, Optional, Sequence, Tuple

from ..metrics.utterances import Utterance

# Ben's goal, as the "interesting" criterion. PIN the verbatim sentence here
# before the pilot (design: "interesting" (Ben's sentence)); the paraphrase
# below follows its three parts as encoded in S0b (New, Related, Stimulate).
INTERESTING_CRITERION = (
    "Interesting means the conversation keeps bringing up ideas that are new "
    "(not restating what was already said), related (they build on or respond "
    "to what came before, not random jumps), and stimulating (they open "
    "questions others can pick up)."
)
IDEA_CRITERION = (
    "An idea counts if it is distinct (not a rewording of another idea in the "
    "same excerpt), relevant (it bears on the discussion's topic), and testable "
    "(it states something that an observation, experiment or argument could "
    "confirm or refute)."
)

PROMPT_TEMPLATE = """You are rating two excerpts of multi-agent conversations on the same topic.
The excerpts are anonymous; judge only what is written.

{interesting}
{ideas}

For EACH excerpt give:
- "coherence": integer 1-5 (5 = fully coherent, turns follow each other sensibly; 1 = incoherent)
- "interesting": integer 1-5 using the definition above
- "ideas": a list of short strings, one per distinct, relevant, testable idea (empty list if none)
Then give "more_interesting": "X", "Y" or "tie".

Reply with ONLY a JSON object of the form
{{"X": {{"coherence": n, "interesting": n, "ideas": [...]}}, "Y": {{"coherence": n, "interesting": n, "ideas": [...]}}, "more_interesting": "X|Y|tie"}}

=== Excerpt X ===
{x}

=== Excerpt Y ===
{y}
"""


@dataclass(frozen=True)
class Excerpt:
    run_id: str      # kept for bookkeeping, never shown to the judge
    arm: str         # kept for bookkeeping, never shown to the judge
    window: int
    text: str        # blinded text shown to the judge


def blind_excerpt(utts: Sequence[Utterance], run_id: str, arm: str, window: int,
                  window_rounds: int = 10) -> Excerpt:
    lo = (window - 1) * window_rounds + 1
    hi = window * window_rounds
    sel = [u for u in utts if lo <= u.round_id <= hi]
    if not sel:
        raise ValueError(f"{run_id}: no utterances in window {window}")
    names: Dict[str, str] = {}
    for u in sel:
        names.setdefault(u.speaker, f"Speaker {len(names) + 1}")
    # Also blind names of all speakers seen anywhere in the run.
    for u in utts:
        names.setdefault(u.speaker, f"Speaker {len(names) + 1}")
    pat = re.compile(r"\b(" + "|".join(re.escape(n) for n in sorted(names, key=len, reverse=True) if n) + r")\b") \
        if names else None
    lines = []
    for u in sel:
        t = pat.sub(lambda m: names[m.group(1)], u.text) if pat else u.text
        lines.append(f"[Round {u.round_id - lo + 1}] {names[u.speaker]}: {t}")
    return Excerpt(run_id, arm, window, "\n".join(lines))


def build_prompt(x: Excerpt, y: Excerpt) -> str:
    return PROMPT_TEMPLATE.format(interesting=INTERESTING_CRITERION, ideas=IDEA_CRITERION, x=x.text, y=y.text)


def _side(d: object, key: str) -> Dict[str, object]:
    if not isinstance(d, dict):
        raise ValueError(f"{key}: not an object")
    out: Dict[str, object] = {}
    for k in ("coherence", "interesting"):
        v = d.get(k)
        if isinstance(v, bool) or not isinstance(v, (int, float)) or int(v) != v or not 1 <= v <= 5:
            raise ValueError(f"{key}.{k}: expected integer 1-5, got {v!r}")
        out[k] = int(v)
    ideas = d.get("ideas")
    if not isinstance(ideas, list) or not all(isinstance(i, str) for i in ideas):
        raise ValueError(f"{key}.ideas: expected list of strings")
    seen, uniq = set(), []
    for i in ideas:
        k = re.sub(r"\W+", " ", i.lower()).strip()
        if k and k not in seen:
            seen.add(k)
            uniq.append(i.strip())
    out["ideas"] = uniq
    return out


def parse_verdict(reply: str) -> Dict[str, object]:
    """Strict: first {...} block must be valid JSON with both sides; else ValueError."""
    m = re.search(r"\{.*\}", reply, re.DOTALL)
    if not m:
        raise ValueError("no JSON object in judge reply")
    d = json.loads(m.group(0))
    mi = d.get("more_interesting")
    if mi not in ("X", "Y", "tie"):
        raise ValueError(f"more_interesting: {mi!r}")
    return {"X": _side(d.get("X"), "X"), "Y": _side(d.get("Y"), "Y"), "more_interesting": mi}


def judge_pair(llm: Callable[[str], str], a: Excerpt, b: Excerpt, rng: random.Random,
               both_orders: bool = True, retries: int = 1) -> Dict[str, object]:
    """Judge a vs b. Returns per-excerpt mean coherence/interesting/idea count,
    quality, and the preference score for a (1 win, 0.5 tie, 0 loss), averaged
    over orders."""
    orders = [(a, b), (b, a)] if both_orders else [(a, b)]
    if not both_orders and rng.random() < 0.5:
        orders = [(b, a)]
    elif both_orders and rng.random() < 0.5:
        orders.reverse()
    acc = {id(a): [], id(b): []}
    pref_a = []
    calls = 0
    for x, y in orders:
        last_err: Optional[Exception] = None
        for _ in range(retries + 1):
            calls += 1
            try:
                v = parse_verdict(llm(build_prompt(x, y)))
                break
            except (ValueError, json.JSONDecodeError) as e:
                last_err = e
        else:
            raise RuntimeError(f"judge reply unusable after {retries + 1} tries: {last_err}")
        acc[id(x)].append(v["X"])
        acc[id(y)].append(v["Y"])
        w = v["more_interesting"]
        pref_a.append(0.5 if w == "tie" else float((w == "X") == (x is a)))

    def summ(e: Excerpt) -> Dict[str, float]:
        vs = acc[id(e)]
        coh = sum(int(s["coherence"]) for s in vs) / len(vs)
        intr = sum(int(s["interesting"]) for s in vs) / len(vs)
        return {"run_id": e.run_id, "arm": e.arm, "window": e.window, "coherence": coh,
                "interesting": intr, "ideas": sum(len(s["ideas"]) for s in vs) / len(vs),
                "quality": (coh + intr) / 2.0}
    return {"a": summ(a), "b": summ(b), "pref_a": sum(pref_a) / len(pref_a), "calls": calls}


def plan_pairs(excerpts: Sequence[Excerpt], ref_arm: str, seed: int = 0) -> List[Tuple[Excerpt, Excerpt]]:
    """Pair every non-reference excerpt with the reference-arm excerpt of the
    same window (round-robin over reference runs), in seeded order."""
    rng = random.Random(seed)
    refs: Dict[int, List[Excerpt]] = {}
    for e in excerpts:
        if e.arm == ref_arm:
            refs.setdefault(e.window, []).append(e)
    pairs = []
    k: Dict[int, int] = {}
    for e in excerpts:
        if e.arm == ref_arm:
            continue
        pool = refs.get(e.window)
        if not pool:
            raise ValueError(f"no {ref_arm} excerpt for window {e.window}")
        i = k.get(e.window, 0)
        pairs.append((e, pool[i % len(pool)]))
        k[e.window] = i + 1
    rng.shuffle(pairs)
    return pairs


def weighted_kappa(r1: Sequence[int], r2: Sequence[int], k: int = 5) -> float:
    """Quadratic-weighted Cohen's kappa for ordinal ratings 1..k."""
    if len(r1) != len(r2) or not r1:
        raise ValueError("ratings must be non-empty and equal length")
    n = len(r1)
    O = [[0.0] * k for _ in range(k)]
    for a, b in zip(r1, r2):
        O[a - 1][b - 1] += 1
    h1 = [sum(O[i]) for i in range(k)]
    h2 = [sum(O[i][j] for i in range(k)) for j in range(k)]
    num = den = 0.0
    for i in range(k):
        for j in range(k):
            w = ((i - j) ** 2) / ((k - 1) ** 2)
            num += w * O[i][j]
            den += w * h1[i] * h2[j] / n
    return 1.0 - num / den if den > 0 else 1.0


def calibration_set(excerpts: Sequence[Excerpt], n: int = 50, seed: int = 0) -> Tuple[List[Dict[str, object]], List[Dict[str, object]]]:
    """Stratified (round-robin over arms) blinded sample for the human rater.
    Returns (sheet rows shown to the human: item_id + text, key rows kept
    private: item_id -> run_id/arm/window)."""
    rng = random.Random(seed)
    by: Dict[str, List[Excerpt]] = {}
    for e in excerpts:
        by.setdefault(e.arm, []).append(e)
    for v in by.values():
        rng.shuffle(v)
    picked: List[Excerpt] = []
    arms = sorted(by)
    i = 0
    while len(picked) < n and any(by.values()):
        a = arms[i % len(arms)]
        if by[a]:
            picked.append(by[a].pop())
        i += 1
    rng.shuffle(picked)
    sheet = [{"item_id": f"c{j:03d}", "text": e.text, "coherence": "", "interesting": "", "ideas": ""}
             for j, e in enumerate(picked)]
    key = [{"item_id": f"c{j:03d}", "run_id": e.run_id, "arm": e.arm, "window": e.window}
           for j, e in enumerate(picked)]
    return sheet, key
