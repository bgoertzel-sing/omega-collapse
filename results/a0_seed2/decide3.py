# Both gates on A0_s0/s1/s2. Canary: s0/s1 curves must equal the committed windows_400.json.
import json,sys
sys.path.insert(0,'/hive/protomega/work/omega-collapse/wt-gate-seed3')
from omega_collapse.eval.go_rule import A0Curve,RunSummary,decide,revised_a0_gate
new=json.load(open('windows_3seeds.json'));ref=json.load(open('/hive/protomega/work/omega-collapse/wt-gate-seed3/results/s1_oa_400/windows_400.json'))
for n in ('A0_s0','A0_s1'):
    a=new['runs'][n]['curve_within_first'];b=ref['runs'][n]['curve_within_first']
    assert len(a)==40 and max(abs(x-y) for x,y in zip(a,b))<1e-9, n
print('canary s0/s1 curves identical to windows_400.json: OK')
print('spend:',{k:v for k,v in new.items() if k!='runs'})
curves,summ=[],[]
for n in ('A0_s0','A0_s1','A0_s2'):
    r=new['runs'][n];s=int(n[-1]);c=r['curve_within_first']
    assert len(c)==40 and r['n_rounds']==400,n
    curves.append(A0Curve(s,[(10*i+1,10*i+10,v) for i,v in enumerate(c)]))
    w=r['windows']['200'];summ.append(RunSummary('A0',s,0.0,w['within_first'],w['slope_per100'],0.0,False,None,True))
    print(n,'win101-200 within_first=%.4f slope/100=%.4f'%(w['within_first'],w['slope_per100']))
for k in ('A0_s0','A0_s1','A0_s2'):
    pass
print('per-seed revised:');[print(' s%d'%c.seed,json.dumps(revised_a0_gate([c]))) for c in curves]
print('pooled revised s0-s2:',json.dumps(revised_a0_gate(curves)))
print('pooled revised s0-s1:',json.dumps(revised_a0_gate(curves[:2])))
f=decide(summ,{});print('FROZEN:',f.outcome,json.dumps(f.gates.get('frozen_a0_gate_344c7ae')))
try: d=decide(summ,{},a0_curves=curves);print('REVISED decide:',d.outcome,json.dumps(d.checks))
except ValueError as e: print('REVISED decide: passes A0 -> ValueError (other arms required):',e)
