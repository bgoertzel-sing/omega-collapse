import os
import sys,collections;sys.path.insert(0,'.')
import tools.health.reader as R
for run in sys.argv[1:]:
    P=R.prediction_pairs(R.load_run(os.environ['RUNS_DIR']+'/'+run)) or []
    c=collections.Counter(a['kind'] for a in P if a['need']=='novelty')
    print(run,'v2 samples/kind (attempts, x4 needs):',dict(sorted(c.items())),'total',sum(c.values()))
