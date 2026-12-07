# 05:31 12-07: S1-DS decision. Frozen decide() line + variant with A0 range check skipped (order). Code under repo/ is unchanged.
import json,glob,sys,dataclasses
sys.path.insert(0,'repo')
from omega_collapse.eval.go_rule import RunSummary,Thresholds,decide
runs=[];cross={}
for f in ([sys.argv[1]] if len(sys.argv)>1 else sorted(g for g in glob.glob('score_ds/*_score.json') if 'ALL_' not in g)):
    d=json.load(open(f))
    for s in d['runs']:
        rid=s['run_id']; jf=f'judge_ds/{rid}/judge.json'
        try: jq=float(json.load(open(jf))['quality'])
        except Exception: jq=None
        runs.append(RunSummary(s['arm'],int(s['seed']),float(s['within_late_reanchored']),float(s['within_late_first']),
          float(s['late_slope_per100']),float(s['vendi_late']),bool(s['lexical']['plateau']),jq,bool(s['gate_ok']) and bool(s['vendi_qc_ok'])))
xs=json.load(open(sys.argv[1])) if len(sys.argv)>1 else {}
cross=xs.get('cross_run',{})
print('runs:',sorted(f'{r.arm}_s{r.seed}' for r in runs)); print('cross_run:',cross)
def show(tag,th):
    try: d=decide(runs,cross,th); print(tag,d.outcome,json.dumps(d.checks),d.reasons)
    except Exception as e: print(tag,'ERROR',repr(e))
show('FROZEN',Thresholds())
show('A0_RANGE_SKIPPED',dataclasses.replace(Thresholds(),a0_within_range=(-1e9,1e9)))
show('INFO_A0_RANGE+SLOPE_SKIPPED',dataclasses.replace(Thresholds(),a0_within_range=(-1e9,1e9),a0_max_abs_late_slope=1e9))
