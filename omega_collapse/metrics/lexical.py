"""Lexical growth and degeneration guards.

Port of Kong & Lai (MIT) metrics/compute_lexical_diversity.py: tokenise
(NFKD->ascii, lowercase, [a-z]+, 2..20 chars, small stopword list),
10-round windows, cumulative unique types, per-window new types.

Added for the omega-collapse GO rule (design v2, "degeneration guards"):
- lexical_plateau(): an RL-style plateau = late-half growth of
  cumulative types collapses relative to the early half.
- ngram_repetition_rate(): share of a window's n-grams already seen
  earlier in the same run (default n=4).
stdlib only.
"""
from __future__ import annotations

import re
import unicodedata
from typing import Dict, List, Sequence, Tuple

TOKEN_RE = re.compile(r"[a-z]+")
STOPWORDS = {
    "the", "a", "an", "and", "or", "of", "to", "in", "is", "are", "was", "were", "be",
    "been", "being", "for", "on", "with", "as", "at", "by", "from", "that", "this",
    "it", "its", "into", "about", "than",
}
WINDOW_SIZE = 10
PLATEAU_RATIO = 0.10   # late-half mean new types / early-half mean new types


def tokenise(txt: str) -> List[str]:
    txt = unicodedata.normalize("NFKD", txt).encode("ascii", "ignore").decode("ascii").lower()
    return [t for t in TOKEN_RE.findall(txt) if 2 <= len(t) <= 20 and t not in STOPWORDS]


def tokens_by_window(utterances: Sequence[Tuple[int, str]], window: int = WINDOW_SIZE) -> Dict[int, List[str]]:
    """utterances: (round_id, text) in transcript order -> {window_id: tokens}.
    Windows are fixed by round number (1-10 -> 1). Note: the paper groups the
    sorted *observed* rounds into blocks of 10; for complete runs these agree."""
    out: Dict[int, List[str]] = {}
    for rnd, text in utterances:
        out.setdefault((rnd - 1) // window + 1, []).extend(tokenise(text))
    return {k: out[k] for k in sorted(out)}


def cumulative_types(tok_by_win: Dict[int, List[str]]) -> Tuple[List[int], List[int]]:
    seen: set = set()
    xs: List[int] = []
    ys: List[int] = []
    for w in sorted(tok_by_win):
        seen.update(tok_by_win[w])
        xs.append(w)
        ys.append(len(seen))
    return xs, ys


def new_types(cum: Sequence[int]) -> List[int]:
    return [cum[0]] + [cum[i] - cum[i - 1] for i in range(1, len(cum))] if cum else []


def lexical_plateau(cum: Sequence[int], ratio: float = PLATEAU_RATIO) -> Dict[str, object]:
    """Plateau if mean new types/window over the late half < ratio x mean over
    the early half (window 1 excluded: it is all-new by construction)."""
    d = new_types(cum)
    if len(d) < 4:
        raise ValueError("need >= 4 windows for a plateau check")
    half = len(d) // 2
    early = d[1:half]
    late = d[half:]
    e = sum(early) / len(early)
    l_ = sum(late) / len(late)
    r = (l_ / e) if e > 0 else 0.0
    return {"early_new_per_window": e, "late_new_per_window": l_, "late_early_ratio": r,
            "plateau": bool(r < ratio)}


def ngram_repetition_rate(tok_by_win: Dict[int, List[str]], n: int = 4) -> Dict[int, float]:
    """For each window: share of its n-grams (token positions) already seen in
    earlier windows of the same run. 0 = all new; 1 = pure repetition.
    Window 1 is 0 by definition; empty windows give NaN."""
    seen: set = set()
    out: Dict[int, float] = {}
    for w in sorted(tok_by_win):
        t = tok_by_win[w]
        grams = [tuple(t[i:i + n]) for i in range(len(t) - n + 1)]
        out[w] = (sum(g in seen for g in grams) / len(grams)) if grams else float("nan")
        seen.update(grams)
    return out
