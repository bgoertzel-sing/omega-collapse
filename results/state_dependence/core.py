"""Does the best move kind depend on the state of the talk? The rule's arithmetic (no I/O, no model).

Rule: order t-2026-12-28-omega-collapse-state-dependence-check, fixed before computing. See REPORT.md.
Data layout: a list of runs, each a dict of arrays over its analysed turns, in transcript order:
  fold (dev round), kind [n] index, adm [n, K] bool, t [n, 2] timetable, s [n, 3] state, y [n] outcome.
Least-squares predictions do not change when features are shifted or rescaled (every model here has an intercept per
kind), so features are scaled once with pooled constants; tests check this equals scaling on each fold's training runs.
"""
import numpy as np

KINDS = ["connect_clusters", "develop_neglected", "far_recall", "objection", "predict", "revive_stale"]
K = len(KINDS)
RECALL = {"far_recall", "revive_stale"}
WINDOW, RECALL_CAP, MIN_SHIFT = 10, 20, 20


def zscore(x):
    sd = x.std()
    if not sd > 0:
        raise ValueError("outcome has no spread within the run")
    return (x - x.mean()) / sd


def combine(N, T, U):
    """Primary outcome C for one run: mean of the three z-scores, scaled to SD 1 again."""
    return zscore((zscore(N) + zscore(T) + zscore(U)) / 3)


def novelty(E):
    """1 - max cosine to every earlier utterance; the first has none (nan)."""
    S = E @ E.T
    return np.array([np.nan] + [1.0 - float(S[i, :i].max()) for i in range(1, len(E))])


def state_features(E, topic, i, nov=None):
    """(s1, s2, s3) for the turn at transcript index i, from utterances i-10 .. i-1 only; None if fewer than 10.
    The run's first utterance has no novelty; where it is in the window (i = 10 only) s1 is the mean of the other 9."""
    if i < WINDOW:
        return None
    W = E[i - WINDOW:i]
    n = (novelty(E[:i]) if nov is None else nov)[i - WINDOW:i]
    P = W @ W.T
    return [float(np.nanmean(n)), float((W @ topic).mean()), float(P[np.triu_indices(WINDOW, 1)].mean())]


def since_recall(moves):
    """moves: [(round, kind)] in order. Rounds since the last recall move by any agent before each turn, capped."""
    out, last = [], None
    for rnd, kind in moves:
        out.append(RECALL_CAP if last is None else min(RECALL_CAP, rnd - last))
        if kind in RECALL:
            last = rnd
    return out


def scaled(runs):
    """Runs with t and s put on pooled mean 0, SD 1."""
    out = [dict(r) for r in runs]
    for key in ("t", "s"):
        A = np.vstack([r[key] for r in runs])
        m, sd = A.mean(0), A.std(0)
        for r in out:
            r[key] = (r[key] - m) / sd
    return out


class Problem:
    """Everything that stays the same when only the states move."""

    def __init__(self, runs, fixed_time=True):
        """fixed_time=False drops the timetable from the Fixed model only (description, not the rule)."""
        self.runs = runs
        self.nt = runs[0]["t"].shape[1]
        self.folds = sorted({r["fold"] for r in runs})
        self.onehot = [np.eye(K)[r["kind"]] for r in runs]
        self.timepart = [np.hstack([o] + [o * r["t"][:, [j]] for j in range(self.nt)])
                         for o, r in zip(self.onehot, runs)]
        n0 = K * (1 + self.nt)
        self.fixed_cols = np.arange(n0 + 3)                                          # kind, kind x time, s main
        if not fixed_time:
            self.fixed_cols = np.r_[np.arange(K), np.arange(n0, n0 + 3)]
        self.state_cols = np.r_[np.arange(n0), np.arange(n0 + 3, n0 + 3 + 3 * K)]    # the same, s slope per kind
        self.n0 = n0

    def _predict(self, beta, r, s, per_kind):
        P = beta[:K] + sum(r["t"][:, [j]] * beta[K * (1 + j):K * (2 + j)] for j in range(self.nt))
        b = beta[self.n0:]
        return P + (s @ b.reshape(3, K) if per_kind else (s @ b)[:, None])

    def gains(self, S=None, Y=None, detail=False):
        """G per run: value(State) - value(Fixed), each run scored by models fitted without its dev round."""
        S = [r["s"] for r in self.runs] if S is None else S
        Y = [r["y"] for r in self.runs] if Y is None else Y
        grams, xy = [], []
        for o, tp, s, y in zip(self.onehot, self.timepart, S, Y):
            X = np.hstack([tp, s] + [o * s[:, [j]] for j in range(3)])
            grams.append(X.T @ X)
            xy.append(X.T @ y)
        out, info = np.zeros(len(self.runs)), []
        for f in self.folds:
            tr = [i for i, r in enumerate(self.runs) if r["fold"] != f]
            G, b = sum(grams[i] for i in tr), sum(xy[i] for i in tr)
            bf = np.zeros(self.n0 + 3)
            bf[self.fixed_cols] = _solve(G, b, self.fixed_cols)
            bs = _solve(G, b, self.state_cols)
            for i, r in enumerate(self.runs):
                if r["fold"] != f:
                    continue
                pf = self._predict(bf, r, S[i], False)
                ps = self._predict(bs, r, S[i], True)
                vf, af = policy_value(pf, pf, r, Y[i])
                vs, as_ = policy_value(ps, pf, r, Y[i])
                out[i] = vs - vf
                info.append({"run": i, "value_fixed": vf, "value_state": vs, "picks_differ": float((af != as_).mean())})
        return (out, sorted(info, key=lambda d: d["run"])) if detail else out


def _solve(G, b, cols):
    A = G[np.ix_(cols, cols)]
    return np.linalg.lstsq(A, b[cols], rcond=None)[0]


def policy_value(pick_from, base, r, y):
    """Doubly robust value of 'pick the best admissible kind by pick_from', with base as the predictions."""
    n = np.arange(len(y))
    a = np.where(r["adm"], pick_from, -np.inf).argmax(1)
    pred = base[n, a]
    return float((pred + (a == r["kind"]) * (y - pred) * r["adm"].sum(1)).mean()), a


def shift_states(S, rng):
    """Each run's state rows moved round a circle by a random offset at least MIN_SHIFT turns from where they were."""
    out = []
    for s in S:
        if len(s) < 2 * MIN_SHIFT + 1:
            raise ValueError("run too short to shift")
        out.append(np.roll(s, int(rng.integers(MIN_SHIFT, len(s) - MIN_SHIFT + 1)), axis=0))
    return out


def test_state(problem, rng, shuffles, S=None, Y=None):
    """The rule: G, one-sided p, runs with G > 0, verdict."""
    S = [r["s"] for r in problem.runs] if S is None else S
    g, info = problem.gains(S, Y, detail=True)
    G = float(g.mean())
    null = np.array([problem.gains(shift_states(S, rng), Y).mean() for _ in range(shuffles)])
    p = float((1 + (null >= G).sum()) / (1 + shuffles))
    pos = int((g > 0).sum())
    return {"G": G, "p": p, "runs_positive": pos, "n_runs": len(g), "verdict": verdict(G, p, pos),
            "G_per_run": [float(x) for x in g], "null_mean": float(null.mean()),
            "null_q95": float(np.quantile(null, 0.95)), "shuffles": shuffles, "per_run": info}


def verdict(G, p, positive):
    return "YES" if G >= 0.05 and p < 0.05 and positive >= 8 else "NO"


def plant(problem, S, w, gain):
    """Outcomes with a kind x s1 effect a * w[kind] * s1 added, a sized so that the best state policy gains `gain`
    over the best timetable policy, under a true mean made of the Fixed model fitted to all runs plus the effect."""
    runs = problem.runs
    Y = [r["y"] for r in runs]
    if gain == 0:
        return Y, 0.0
    X = np.vstack([np.hstack([tp, s]) for tp, s in zip(problem.timepart, S)])
    beta = np.linalg.lstsq(X, np.concatenate(Y), rcond=None)[0]
    F = np.vstack([problem._predict(beta, r, s, False) for r, s in zip(runs, S)])
    adm = np.vstack([r["adm"] for r in runs])
    z = np.concatenate([s[:, 0] for s in S])
    Tm = np.vstack([r["t"] for r in runs])
    Tm = np.hstack([np.ones((len(Tm), 1)), Tm])
    zt = Tm @ np.linalg.lstsq(Tm, z, rcond=None)[0]          # what a timetable can know of s1
    wt = np.concatenate([np.full(len(r["y"]), 1.0 / (len(r["y"]) * len(runs))) for r in runs])
    n = np.arange(len(z))

    def gained(a):
        mu = F + a * z[:, None] * w
        best = np.where(adm, mu, -np.inf).argmax(1)
        fixed = np.where(adm, F + a * zt[:, None] * w, -np.inf).argmax(1)
        return float(wt @ (mu[n, best] - mu[n, fixed]))
    lo, hi = 0.0, 0.01
    while gained(hi) < gain:
        hi *= 2
        if hi > 1e3:
            raise ValueError("cannot reach the planted gain")
    for _ in range(40):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if gained(mid) < gain else (lo, mid)
    return [y + hi * w[r["kind"]] * s[:, 0] for y, r, s in zip(Y, runs, S)], hi


def random_weights(rng):
    w = rng.normal(size=K)
    w -= w.mean()
    return w / w.std()
