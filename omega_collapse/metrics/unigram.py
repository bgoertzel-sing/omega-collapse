"""Empirical-frequency IID unigram reference for lexical accumulation.

Port of the paper's lexical_unigram_reference/analyze_unigram_baseline.py
(expected_cumulative_vocabulary, expected_new_types, analyze_runs per run),
numpy only. Per run: p_v = count_v / total over the run's own lexical token
stream (lexical.tokenise, same tokeniser and stopwords). For each interval the
observed cumulative / new types are compared with their expectation under
IID draws from p:
    E[cum types after T tokens]        = sum_v 1 - (1 - p_v)^T
    E[new types in n tokens after m]   = sum_v (1 - p_v)^m [1 - (1 - p_v)^n]
Column names follow the paper's run_interval_results.csv / run_summary.csv.
The paper's segments are for 1000-round runs (early 1-20, late 81-100); the
pilot has 200 rounds, so segments are a parameter (default: early 1-5,
late 11-20 = rounds 101-200, the pilot's late window)."""
from __future__ import annotations

import math
from collections import Counter
from typing import Dict, List, Sequence, Tuple

import numpy as np

PILOT_SEGMENTS = {"trajectory": tuple(range(1, 21)), "early_1_5": tuple(range(1, 6)),
                  "late_11_20": tuple(range(11, 21))}


def expected_cumulative_vocabulary(probabilities: np.ndarray, token_exposure: int) -> float:
    """Return sum_v [1 - (1 - p_v)^T]."""
    if token_exposure < 0:
        raise ValueError("Token exposure must be nonnegative")
    with np.errstate(divide="ignore", invalid="ignore"):
        log_q = np.log1p(-probabilities)
        discovery = -np.expm1(token_exposure * log_q)
    if token_exposure == 0:
        discovery = np.zeros_like(probabilities)
    return float(np.sum(discovery))


def expected_new_types(probabilities: np.ndarray, preceding_tokens: int, interval_tokens: int) -> float:
    """Return sum_v (1-p_v)^m [1-(1-p_v)^n]."""
    if preceding_tokens < 0 or interval_tokens < 0:
        raise ValueError("Token exposures must be nonnegative")
    with np.errstate(divide="ignore", invalid="ignore"):
        log_q = np.log1p(-probabilities)
        survived_before = (np.ones_like(probabilities) if preceding_tokens == 0
                           else np.exp(preceding_tokens * log_q))
        discovered_current = -np.expm1(interval_tokens * log_q)
    return float(np.sum(survived_before * discovered_current))


def unigram_reference(tok_by_win: Dict[int, List[str]], run_id: str = "",
                      segments: Dict[str, Sequence[int]] = PILOT_SEGMENTS,
                      window_size: int = 10) -> Tuple[List[dict], dict]:
    """Per-interval rows and a run summary, as the paper's analyze_runs.
    Windows with no tokens are absent (as in the paper's rounds_to_windows)."""
    counts = Counter(t for w in tok_by_win.values() for t in w)
    total = sum(counts.values())
    if total == 0:
        raise ValueError(f"{run_id}: no lexical tokens")
    support = len(counts)
    p = np.asarray(list(counts.values()), dtype=float) / total
    if not math.isclose(float(p.sum()), 1.0, rel_tol=0, abs_tol=1e-12):
        raise AssertionError(f"Probabilities do not sum to one for {run_id}")
    seen: set = set()
    cum_tok = 0
    rows: List[dict] = []
    for k in sorted(tok_by_win):
        toks = tok_by_win[k]
        n = len(toks)
        if n == 0:
            continue
        before = cum_tok
        cum_tok += n
        novel = set(toks) - seen
        seen.update(toks)
        e_cum = expected_cumulative_vocabulary(p, cum_tok)
        e_new = expected_new_types(p, before, n)
        if abs(e_new - (e_cum - expected_cumulative_vocabulary(p, before))) > 1e-8:
            raise AssertionError(f"Analytical identity failed for {run_id}, interval {k}")
        obs_rate = 100.0 * len(novel) / n
        exp_rate = 100.0 * e_new / n
        rows.append({"run_id": run_id, "interval_index": k, "round_start": (k - 1) * window_size + 1,
                     "round_end": k * window_size, "interval_lexical_tokens": n,
                     "cumulative_lexical_tokens_before": before, "cumulative_lexical_tokens": cum_tok,
                     "observed_cumulative_unique_unigrams": len(seen),
                     "unigram_expected_cumulative_unique_unigrams": e_cum,
                     "cumulative_observed_minus_unigram": len(seen) - e_cum,
                     "observed_new_unique_unigrams": len(novel),
                     "unigram_expected_new_unique_unigrams": e_new,
                     "observed_new_types_per_100_tokens": obs_rate,
                     "unigram_expected_new_types_per_100_tokens": exp_rate,
                     "new_rate_observed_minus_unigram": obs_rate - exp_rate,
                     "empirical_unigram_support_size": support})
    if cum_tok != total or len(seen) != support:
        raise AssertionError(f"Final token/support consistency check failed for {run_id}")
    summ = {"run_id": run_id, "lexical_tokens": total, "vocabulary_size": support}
    for prefix, ids in segments.items():
        part = [r for r in rows if r["interval_index"] in set(ids)]
        den = sum(r["interval_lexical_tokens"] for r in part)
        o = 100.0 * sum(r["observed_new_unique_unigrams"] for r in part) / den if den else float("nan")
        e = 100.0 * sum(r["unigram_expected_new_unique_unigrams"] for r in part) / den if den else float("nan")
        summ[f"{prefix}_observed_rate_per_100"] = o
        summ[f"{prefix}_unigram_rate_per_100"] = e
        summ[f"{prefix}_observed_minus_unigram"] = o - e
    return rows, summ
