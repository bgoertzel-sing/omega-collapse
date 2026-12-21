import random,json,sys
from pathlib import Path
from collections import defaultdict
from omega_collapse.eval.judge_runs import collect_excerpts
from omega_collapse.eval.judge import plan_pairs
rng=random.Random(0); w=sorted(rng.sample(range(11,21),5))
plan=[(a.run_id,b.run_id,a.window) for a,b in plan_pairs(collect_excerpts(Path('/home/omegarunner/work/pf_eval'),w),'B',0)]
for att,log in [('1','/home/omegarunner/work/pf_out/attempt1/judge_log.jsonl'),('2','/home/omegarunner/work/pf_out/attempt2/judge_log.jsonl'),('3','/home/omegarunner/work/pf_eval/judge_log.jsonl')]:
    L=[json.loads(l) for l in open(log)]
    groups=[]
    for d in L:
        if groups and abs(groups[-1][-1]['in']-d['in'])<=3: groups[-1].append(d)
        else: groups.append([d])
    print(f'== attempt {att}: calls {len(L)}, length {sum(d["finish"]=="length" for d in L)}, pair-groups {len(groups)}')
    per=defaultdict(lambda:[0,0])
    for i,g in enumerate(groups):
        p=plan[i]
        for r in (p[0],p[1]):
            per[r][0]+=len(g); per[r][1]+=sum(d['finish']=='length' for d in g)
        tr=[(d['max_tokens'],d['out']) for d in g if d['finish']=='length']
        if tr: print(f'  pair {i+1} {p[0]} vs {p[1]} w{p[2]}: in~{g[0]["in"]} calls {len(g)} length {tr}')
    print('  per run (calls touching run, length):',{k:tuple(v) for k,v in sorted(per.items())})
