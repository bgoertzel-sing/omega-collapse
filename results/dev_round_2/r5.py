import os
import sys,collections;sys.path.insert(0,'.')
import tools.health.reader as R
import numpy as np
def r(p):
    if len(p)<5: return None
    x=np.array([a['predicted'] for a in p]);y=np.array([a['realised'] for a in p])
    if x.std()==0 or y.std()==0: return 'const'
    return round(float(np.corrcoef(x,y)[0,1]),3)
for run in sys.argv[1:]:
    P=R.prediction_pairs(R.load_run(os.environ['RUNS_DIR']+'/'+run)) if hasattr(R,'load_run') else None
    if P is None: print(run,'no pairs / no load_run', [n for n in dir(R) if 'load' in n or 'read' in n]); continue
    print(run,'all',r(P),len(P))
    for key in ('need','kind'):
        g=collections.defaultdict(list)
        for a in P: g[a[key]].append(a)
        print(' by',key,{k:(r(v),len(v)) for k,v in sorted(g.items(),key=lambda t:str(t[0]))})
print('--- excluding closure; closure realised spread')
for run in sys.argv[1:]:
    P=R.prediction_pairs(R.load_run(os.environ['RUNS_DIR']+'/'+run))
    q=[a for a in P if a['need']!='closure']; c=[a['realised'] for a in P if a['need']=='closure']
    cp=[a['predicted'] for a in P if a['need']=='closure']
    print(run,'r_noclo',r(q),len(q),'clo realised mean %.4f sd %.4f zero %.2f; pred mean %.4f sd %.4f'%(np.mean(c),np.std(c),np.mean(np.abs(c)<1e-3),np.mean(cp),np.std(cp)))
