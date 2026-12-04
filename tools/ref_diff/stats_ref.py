import sys, numpy as np, pandas as pd, importlib.util
sys.path.insert(0, '.')  # run from the repo root; paper repo path relative to cwd: paper/ (symlink it)
spec = importlib.util.spec_from_file_location('sref', 'paper/statistics/run_factorwise_window_regressions.py')
ref = importlib.util.module_from_spec(spec); sys.modules['sref'] = ref; spec.loader.exec_module(ref)
from omega_collapse.metrics.stats import arm_regression, holm_adjust
g = np.random.default_rng(3); rows = []
eff = {'B': 0.0, 'P': 0.01, 'D': 0.05, 'A': -0.02}
for arm in eff:
    for s in range(2 if arm != 'A' else 3):
        rid = f'{arm}_s{s}'; ro = g.normal(0, 0.02)
        for w in range(11, 21):
            rows.append(dict(arm=arm, run_id=rid, window=w, y=0.3 + eff[arm] + ro + 0.002 * w + g.normal(0, 0.01)))
mine = {r['arm']: r for r in arm_regression(rows, 'B')}
df = pd.DataFrame(rows).rename(columns={'arm': 'experiment_value', 'window': 'window_index', 'run_id': 'cluster_id'})
fit, term, formula = ref.fit_clustered_ols(df, 'B')
worst = 0
names = [n for n in fit.params.index if n.startswith(term + '[T.')]
praw = []
for n in names:
    a = n.split('[T.', 1)[1][:-1]; i = fit.params.index.get_loc(n)
    t1 = fit.t_test(np.eye(len(fit.params))[i])
    c, p, se = float(np.ravel(t1.effect)[0]), float(np.ravel(t1.pvalue)[0]), float(np.ravel(t1.sd)[0])
    praw.append(p)
    d = max(abs(c - mine[a]['coef']), abs(se - mine[a]['se']), abs(p - mine[a]['p_raw'])); worst = max(worst, d)
    print(a, round(c, 6), round(mine[a]['coef'], 6), 'se', round(se, 6), round(mine[a]['se'], 6), 'p', round(p, 6), round(mine[a]['p_raw'], 6))
hr = ref.holm_adjust(praw); hm = holm_adjust(praw)
print('holm maxdiff', max(abs(x - y) for x, y in zip(hr, hm)))
print('WORST', worst)
