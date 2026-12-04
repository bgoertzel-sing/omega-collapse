"""Interval-level regressions with interval fixed effects, cluster-robust
SEs by run, and Holm correction (port of Kong & Lai (MIT)
statistics/run_factorwise_window_regressions.py, numpy-only).

Model (same as the paper's fit_clustered_ols):
    y ~ C(arm, Treatment(reference=ref)) + C(window)
    OLS, cluster-robust covariance (statsmodels "cluster", CR1 small-sample
    factor G/(G-1) * (N-1)/(N-K)), t inference with G-1 df.
y is a diversity (e.g. 1 - cosine). Positive coef = arm more diverse than ref.
Holm family: all non-reference coefficients of one metric x window spec
(the paper also splits by factor and model group; we have one factor, arm).
No scipy: the t CDF uses a regularized incomplete beta continued fraction.
"""
from __future__ import annotations

import math
from typing import Dict, List, Sequence

import numpy as np


def _betacf(a: float, b: float, x: float) -> float:
    MAXIT, EPS, FPMIN = 300, 3e-16, 1e-300
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c, d = 1.0, 1.0 - qab * x / qap
    d = 1.0 / (d if abs(d) > FPMIN else FPMIN)
    h = d
    for m in range(1, MAXIT + 1):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        d = 1.0 / (d if abs(d) > FPMIN else FPMIN)
        c = 1.0 + aa / c
        c = c if abs(c) > FPMIN else FPMIN
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        d = 1.0 / (d if abs(d) > FPMIN else FPMIN)
        c = 1.0 + aa / c
        c = c if abs(c) > FPMIN else FPMIN
        de = d * c
        h *= de
        if abs(de - 1.0) < EPS:
            break
    return h


def betainc_reg(a: float, b: float, x: float) -> float:
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    lbt = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log1p(-x)
    if x < (a + 1.0) / (a + b + 2.0):
        return math.exp(lbt) * _betacf(a, b, x) / a
    return 1.0 - math.exp(lbt) * _betacf(b, a, 1.0 - x) / b


def t_two_sided_p(t: float, df: float) -> float:
    if not math.isfinite(t):
        return float("nan") if math.isnan(t) else 0.0
    return betainc_reg(df / 2.0, 0.5, df / (df + t * t))


def holm_adjust(pvals: Sequence[float]) -> List[float]:
    p = np.asarray(pvals, dtype=float)
    out = np.full_like(p, np.nan)
    mask = np.isfinite(p)
    x = p[mask]
    m = len(x)
    adj = np.empty(m)
    prev = 0.0
    for i, idx in enumerate(np.argsort(x, kind="mergesort")):
        prev = max(prev, min(1.0, (m - i) * x[idx]))
        adj[idx] = prev
    out[mask] = adj
    return out.tolist()


def arm_regression(rows: Sequence[Dict[str, object]], ref: str, y_key: str = "y",
                   arm_key: str = "arm", window_key: str = "window", cluster_key: str = "run_id",
                   windows: Sequence[int] | None = None) -> List[Dict[str, object]]:
    """rows: one per (run, window) with arm, window, run_id, y.
    Returns one row per non-reference arm: coef, se, t, df, p_raw, p_holm, n, clusters."""
    rs = [r for r in rows if (windows is None or int(r[window_key]) in set(windows))
          and r[y_key] is not None and math.isfinite(float(r[y_key]))]
    arms = sorted({str(r[arm_key]) for r in rs})
    if ref not in arms or len(arms) < 2:
        raise ValueError(f"reference arm {ref!r} missing or only one arm: {arms}")
    others = [a for a in arms if a != ref]
    wins = sorted({int(r[window_key]) for r in rs})
    n = len(rs)
    X = np.zeros((n, 1 + len(others) + len(wins) - 1))
    y = np.zeros(n)
    groups = []
    for i, r in enumerate(rs):
        X[i, 0] = 1.0
        a = str(r[arm_key])
        if a != ref:
            X[i, 1 + others.index(a)] = 1.0
        wi = wins.index(int(r[window_key]))
        if wi > 0:
            X[i, 1 + len(others) + wi - 1] = 1.0
        y[i] = float(r[y_key])
        groups.append(str(r[cluster_key]))
    k = X.shape[1]
    if np.linalg.matrix_rank(X) < k:
        raise ValueError("design matrix is rank deficient")
    xtx_inv = np.linalg.inv(X.T @ X)
    beta = xtx_inv @ X.T @ y
    u = y - X @ beta
    G = len(set(groups))
    if G < 2:
        raise ValueError("need >= 2 clusters")
    meat = np.zeros((k, k))
    for g in sorted(set(groups)):
        idx = [i for i, gg in enumerate(groups) if gg == g]
        s = X[idx].T @ u[idx]
        meat += np.outer(s, s)
    corr = (G / (G - 1.0)) * ((n - 1.0) / (n - k))
    cov = corr * xtx_inv @ meat @ xtx_inv
    df = G - 1
    out = []
    for j, a in enumerate(others):
        coef = float(beta[1 + j])
        se = float(math.sqrt(max(cov[1 + j, 1 + j], 0.0)))
        t = coef / se if se > 0 else float("inf") * np.sign(coef)
        out.append({"arm": a, "ref": ref, "coef": coef, "se": se, "t": float(t), "df": df,
                    "p_raw": t_two_sided_p(float(t), df), "n_obs": n, "n_clusters": G})
    for r, p in zip(out, holm_adjust([r["p_raw"] for r in out])):
        r["p_holm"] = p
    return out
