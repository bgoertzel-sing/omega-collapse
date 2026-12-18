import json,sys,collections
for r in sys.argv[1:]:
    c=collections.Counter(); ds=[]
    for l in open(r+'/d2/controller_log.jsonl'):
        try: d=json.loads(l)
        except Exception: continue
        if 'chosen_by' in d: c[d['chosen_by']]+=1
        v=d.get('decide_s')
        if isinstance(v,(int,float)): ds.append(v)
    ds.sort(); n=len(ds)
    q=lambda p: round(ds[min(n-1,int(p*n))],2) if n else None
    print(r,dict(c),'decide_s n',n,'p50',q(.5),'p95',q(.95),'max',round(ds[-1],1) if n else None)
