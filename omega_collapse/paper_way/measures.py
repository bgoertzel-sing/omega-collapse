"""Views and per-interval measures of docs/PAPER_WAY_PLAN.md. Records are dicts with round, speaker, text."""
from __future__ import annotations

from collections import defaultdict
from typing import Dict, List, Sequence

import numpy as np

from omega_harness.s2_eval import equalize

from ..metrics.lexical import cumulative_types, ngram_repetition_rate, tokenise, tokens_by_window
from ..metrics.vendi import RAREFACTION_M, vendi_by_interval

ROUNDS = 10


def window(r: dict) -> int:
    return (int(r["round"]) - 1) // ROUNDS + 1


def by_window(recs: Sequence[dict]) -> Dict[int, List[int]]:
    out = defaultdict(list)
    for i, r in enumerate(recs):
        out[window(r)].append(i)
    if sorted(out) != list(range(1, len(out) + 1)):
        raise ValueError("an interval has no messages")
    return dict(sorted(out.items()))


def words(r: dict) -> int:
    return len(r["text"].split())


def equal_utterance(runs: Dict[str, List[dict]]) -> Dict[str, List[dict]]:
    """The same number of messages k in every interval of every run: k is the smallest count found."""
    clean = {n: [r for r in recs if r["text"].strip()] for n, recs in runs.items()}
    k = min(len(ix) for recs in clean.values() for ix in by_window(recs).values())
    if k < RAREFACTION_M:
        raise ValueError(f"an interval has {k} messages, below Vendi's {RAREFACTION_M}")
    return {n: equalize(recs, {w: k for w in by_window(recs)}) for n, recs in clean.items()}


def _allot(lengths: Sequence[int], total: int) -> List[int]:
    """Words kept per message: min(length, cap), the leftover words going one each to the first capped messages."""
    cap = 0
    while sum(min(n, cap + 1) for n in lengths) <= total and cap < max(lengths):
        cap += 1
    keep = [min(n, cap) for n in lengths]
    left = total - sum(keep)
    for i, n in enumerate(lengths):
        if left and n > cap:
            keep[i] += 1
            left -= 1
    if sum(keep) != total or min(keep) < 1:
        raise ValueError("cannot reach the word total")
    return keep


def equal_length(eq: Dict[str, List[dict]]) -> Dict[str, List[dict]]:
    """From the equal-utterance view: every interval of every run also has the same number of words."""
    total = min(sum(words(recs[i]) for i in ix) for recs in eq.values() for ix in by_window(recs).values())
    out = {}
    for n, recs in eq.items():
        new = [dict(r) for r in recs]
        for ix in by_window(recs).values():
            for i, k in zip(ix, _allot([words(recs[i]) for i in ix], total)):
                new[i]["text"] = " ".join(recs[i]["text"].split()[:k])
        out[n] = new
    return out


def window_texts(recs: Sequence[dict]) -> List[str]:
    return ["\n".join(recs[i]["text"] for i in ix) for ix in by_window(recs).values()]


def distances(W: np.ndarray) -> Dict[str, List[float]]:
    """W: unit rows, one per interval. The first interval has no neighbour before it."""
    return {"to_first": (1 - W @ W[0]).tolist(),
            "to_previous": [float("nan")] + (1 - np.sum(W[1:] * W[:-1], axis=1)).tolist()}


def cross_run(Ws: Dict[str, np.ndarray]) -> List[float]:
    """Mean distance between runs at the same interval, over all pairs, for the intervals all runs have."""
    names = sorted(Ws)
    if len(names) < 2:
        raise ValueError("cross-run distance needs two runs")
    n = min(len(Ws[a]) for a in names)
    pairs = [(a, b) for i, a in enumerate(names) for b in names[i + 1:]]
    return np.mean([1 - np.sum(Ws[a][:n] * Ws[b][:n], axis=1) for a, b in pairs], axis=0).tolist()


def vendi(recs: Sequence[dict], E: np.ndarray, name: str) -> List[float]:
    return [r["mean_S_eff"] for r in vendi_by_interval([(name, [window(r) for r in recs], E)])]


def reference_vendi(runs: Dict[str, List[dict]], Es: Dict[str, np.ndarray], draws: int = 200, seed: int = 0) -> float:
    """Effective number of 30 messages that each come from a different (run, interval) of the set."""
    from ..metrics.vendi import rarefied_vendi
    cells = [Es[n][ix] for n in sorted(runs) for ix in by_window(runs[n]).values()]
    if len(cells) < RAREFACTION_M:
        raise ValueError("too few intervals for the reference")
    g = np.random.default_rng(seed)
    vals = []
    for _ in range(draws):
        pick = g.choice(len(cells), RAREFACTION_M, replace=False)
        x = np.vstack([cells[c][g.integers(len(cells[c]))] for c in pick])
        vals.append(rarefied_vendi(x, n_repeats=1)[0]["mean_S_eff"])
    return float(np.mean(vals))


def expected_nearest(sims: np.ndarray, pool: int) -> float:
    """Exact expected highest similarity among `pool` earlier messages drawn without replacement."""
    s = np.sort(sims)[::-1]
    n = len(s)
    if pool > n:
        raise ValueError("pool larger than the earlier messages")
    p, total = pool / n, 0.0                    # P(the best one is drawn), then P(first drawn is the i-th)
    for i in range(n - pool + 1):
        total += p * s[i]
        if i < n - pool:
            p *= (n - i - pool) / (n - i - 1)
    return float(total)


def nearest_earlier(recs: Sequence[dict], E: np.ndarray) -> Dict[str, List[float]]:
    """Distance of each message to its nearest one in ALL earlier intervals: fixed pool, and raw beside it."""
    ws = by_window(recs)
    pool = len(ws[1])
    fixed, raw = [float("nan")], [float("nan")]
    for w in list(ws)[1:]:
        before = [i for u in range(1, w) for i in ws[u]]
        S = E[ws[w]] @ E[before].T
        fixed.append(float(np.mean([1 - expected_nearest(s, pool) for s in S])))
        raw.append(float(np.mean(1 - S.max(axis=1))))
    return {"nearest_fixed_pool": fixed, "nearest_raw": raw}


def words_measures(recs: Sequence[dict]) -> Dict[str, List[float]]:
    tok = tokens_by_window([(int(r["round"]), r["text"]) for r in recs])
    rep = ngram_repetition_rate(tok)
    return {"vocabulary": [float(x) for x in cumulative_types(tok)[1]], "repeated_4grams": [rep[w] for w in sorted(rep)]}


def uptake(recs: Sequence[dict]) -> Dict[str, List[float]]:
    """Words new to the run per message, and the share of them another speaker uses in the next 10 rounds."""
    last = max(int(r["round"]) for r in recs)
    toks = [set(tokenise(r["text"])) for r in recs]
    uses = defaultdict(list)
    for r, t in zip(recs, toks):
        for x in t:
            uses[x].append((int(r["round"]), r["speaker"]))
    seen, new_n, share = set(), defaultdict(list), defaultdict(list)
    for r, t in zip(recs, toks):
        rnd, new = int(r["round"]), t - seen
        seen |= t
        new_n[window(r)].append(len(new))
        if rnd + ROUNDS <= last:
            share[window(r)] += [any(s != r["speaker"] and rnd <= q <= rnd + ROUNDS for q, s in uses[x]) for x in new]
    ws = list(by_window(recs))
    return {"new_words_per_message": [float(np.mean(new_n[w])) for w in ws],
            "taken_up": [float(np.mean(share[w])) if share[w] else float("nan") for w in ws]}
