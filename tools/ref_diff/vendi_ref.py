import sys, importlib.util, numpy as np, json
sys.path.insert(0, '.')  # run from the repo root; paper repo path relative to cwd: paper/ (symlink it)
spec = importlib.util.spec_from_file_location('ref', 'paper/metrics/compute_embedding_diversity_vendi.py')
ref = importlib.util.module_from_spec(spec); sys.modules["ref"] = ref; spec.loader.exec_module(ref)
from omega_collapse.metrics.vendi import rarefied_vendi
g = np.random.default_rng(7)
worst = 0.0
for n in (30, 37, 55):
    base = g.normal(size=(1, 64)); x = (base + g.normal(size=(n, 64)) * g.uniform(0.2, 2)).astype(np.float32)
    a, qa = ref.compute_rarefied_metrics(x, 30, 200, np.random.default_rng(ref.RAREFACTION_RANDOM_SEED))
    b, qb = rarefied_vendi(x, 30, 200, np.random.default_rng(ref.RAREFACTION_RANDOM_SEED))
    d = max(abs(a[k] - b[k]) for k in a); worst = max(worst, d)
    print(n, round(a['mean_norm_vendi'], 6), round(b['mean_norm_vendi'], 6), 'maxdiff', d, qa == qb)
print('WORST', worst)
