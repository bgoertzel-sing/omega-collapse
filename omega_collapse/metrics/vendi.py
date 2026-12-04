"""Rarefied normalized Vendi per 10-round interval (port of the paper's code).

Source: Kong & Lai, semantic-collapse-replication (MIT),
metrics/compute_embedding_diversity_vendi.py (compute_rarefied_metrics,
vendi_from_eigenvalues, compute_all_intervals). Same constants, same RNG
stream (one default_rng(20260507+30) over runs sorted by run_id, then
windows 1..W), so identical embeddings give identical numbers.
numpy only.
"""
from __future__ import annotations

import math
from typing import Dict, List, Sequence, Tuple

import numpy as np

RAREFACTION_M = 30
N_RAREFACTION_DRAWS = 200
BASE_RANDOM_SEED = 20260507
RAREFACTION_RANDOM_SEED = BASE_RANDOM_SEED + RAREFACTION_M
DRAW_CHUNK_SIZE = 200
EPS = 1e-12


def normalize_rows(x: np.ndarray) -> np.ndarray:
    x = np.asarray(x, dtype=np.float32)
    norms = np.linalg.norm(x, axis=1, keepdims=True)
    norms = np.where(norms <= 0, 1.0, norms)
    return x / norms


def vendi_from_eigenvalues(eigvals: np.ndarray, m: int):
    clipped = np.clip(eigvals, 0.0, None)
    sums = clipped.sum(axis=1, keepdims=True)
    clipped = np.divide(clipped, sums, out=np.zeros_like(clipped), where=sums > 0)
    h_v = -np.sum(clipped * np.log(clipped + EPS), axis=1)
    s_eff = np.exp(h_v)
    norm_v = s_eff / float(m)
    log_s_eff = np.log(s_eff + EPS)
    logit_norm_v = np.log((norm_v + EPS) / (1.0 - norm_v + EPS))
    return h_v, s_eff, norm_v, log_s_eff, logit_norm_v


def _summ(a: np.ndarray, prefix: str) -> Dict[str, float]:
    a = np.asarray(a, dtype=float)
    mean = float(np.mean(a))
    sd = float(np.std(a, ddof=1)) if len(a) > 1 else 0.0
    hw = 1.96 * sd / math.sqrt(len(a)) if len(a) > 1 else 0.0
    return {f"mean_{prefix}": mean, f"sd_{prefix}": sd,
            f"ci95_low_{prefix}": mean - hw, f"ci95_high_{prefix}": mean + hw}


def rarefied_vendi(x_raw: np.ndarray, m: int = RAREFACTION_M,
                   n_repeats: int = N_RAREFACTION_DRAWS,
                   rng: np.random.Generator | None = None) -> Tuple[Dict[str, float], Dict[str, object]]:
    """Mean over n_repeats draws of m rows (without replacement) of
    exp(entropy(eig(Gram/trace)))/m. Returns (summary, qc)."""
    if rng is None:
        rng = np.random.default_rng(RAREFACTION_RANDOM_SEED)
    n = int(x_raw.shape[0])
    if n < m:
        raise ValueError(f"Cannot rarefy {n} messages to m={m}")
    x = normalize_rows(x_raw)
    cols: Dict[str, List[np.ndarray]] = {k: [] for k in ("H_V", "S_eff", "norm_vendi", "log_S_eff", "logit_norm_vendi")}
    min_eig = math.inf
    max_err = 0.0
    if n == m:
        gram = np.matmul(x, x.T).astype(np.float64, copy=False)
        tr = float(np.trace(gram))
        if tr <= 0:
            raise ValueError("Non-positive Gram trace")
        eig = np.linalg.eigvalsh(gram / tr)[None, :]
        min_eig = float(np.min(eig))
        for k, v in zip(cols, vendi_from_eigenvalues(eig, m)):
            cols[k].append(np.repeat(v, n_repeats))
        max_err = float(abs(np.clip(eig, 0.0, None).sum() - 1.0))
    else:
        for start in range(0, n_repeats, DRAW_CHUNK_SIZE):
            chunk = min(DRAW_CHUNK_SIZE, n_repeats - start)
            keys = rng.random((chunk, n), dtype=np.float32)
            idx = np.argpartition(keys, kth=m - 1, axis=1)[:, :m]
            s = x[idx]
            grams = np.einsum("rmd,rnd->rmn", s, s, optimize=True).astype(np.float64, copy=False)
            trs = np.trace(grams, axis1=1, axis2=2)
            if np.any(trs <= 0):
                raise ValueError("Non-positive Gram trace in rarefaction draw")
            eig = np.linalg.eigvalsh(grams / trs[:, None, None])
            min_eig = min(min_eig, float(np.min(eig)))
            max_err = max(max_err, float(np.max(np.abs(np.clip(eig, 0.0, None).sum(axis=1) - 1.0))))
            for k, v in zip(cols, vendi_from_eigenvalues(eig, m)):
                cols[k].append(v)
    d = {k: np.concatenate(v) for k, v in cols.items()}
    summary: Dict[str, float] = {}
    for k in ("H_V", "S_eff", "norm_vendi"):
        summary.update(_summ(d[k], k))
    summary["mean_log_S_eff"] = float(np.mean(d["log_S_eff"]))
    summary["mean_logit_norm_vendi"] = float(np.mean(d["logit_norm_vendi"]))
    qc = {
        "min_raw_eigenvalue": min_eig,
        "max_eigenvalue_sum_error_after_clip": max_err,
        "h_range_ok": bool(np.all((d["H_V"] >= -1e-8) & (d["H_V"] <= math.log(m) + 1e-6))),
        "s_eff_range_ok": bool(np.all((d["S_eff"] >= 1.0 - 1e-6) & (d["S_eff"] <= m + 1e-5))),
        "norm_vendi_range_ok": bool(np.all((d["norm_vendi"] >= 1.0 / m - 1e-6) & (d["norm_vendi"] <= 1.0 + 1e-6))),
    }
    return summary, qc


def vendi_by_interval(runs: Sequence[Tuple[str, Sequence[int], np.ndarray]],
                      m: int = RAREFACTION_M, n_repeats: int = N_RAREFACTION_DRAWS,
                      seed: int = RAREFACTION_RANDOM_SEED,
                      windows: Sequence[int] | None = None) -> List[Dict[str, object]]:
    """runs: (run_id, window_id per utterance row in transcript order, embeddings).
    One RNG stream over runs sorted by run_id then window ids ascending,
    exactly as compute_all_intervals. Raises if a window has < m utterances
    (structural check: refuse, never pad)."""
    rng = np.random.default_rng(seed)
    rows: List[Dict[str, object]] = []
    for run_id, win_ids, emb in sorted(runs, key=lambda r: r[0]):
        win_ids = np.asarray(win_ids, dtype=int)
        if len(win_ids) != emb.shape[0]:
            raise ValueError(f"{run_id}: {len(win_ids)} window ids vs {emb.shape[0]} embeddings")
        ws = list(windows) if windows is not None else sorted(set(win_ids.tolist()))
        for w in ws:
            sel = np.flatnonzero(win_ids == w)  # transcript order == message_index order
            if len(sel) < m:
                raise ValueError(f"{run_id}, interval {w}: {len(sel)} utterances is below m={m}")
            summary, qc = rarefied_vendi(emb[sel], m=m, n_repeats=n_repeats, rng=rng)
            rows.append({"run_id": run_id, "window_id": int(w), "n_utterances": int(len(sel)),
                         "rarefaction_m": m, "n_draws": n_repeats, **summary, **qc})
    return rows
