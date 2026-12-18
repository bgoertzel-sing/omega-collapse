import json,sys,collections
for r in sys.argv[1:]:
    n=0; rv=collections.Counter(); keys=set()
    for l in open((r+'/d2/controller_log.jsonl' if r.startswith('D2') else r+'/controller_log.jsonl')):
        try: d=json.loads(l)
        except Exception: continue
        k=d.get('kind') or (d.get('move') or {}).get('kind')
        if not k: continue
        n+=1
        if k=='revive_stale':
            t=','.join(map(str,d.get('targets') or []))
            rv[str(t)]+=1
        if n==1: keys=list(d.keys())[:12]
    top=rv.most_common(2)
    print(r,'moves',n,'revive',sum(rv.values()),'targets',len(rv),'top',top,'top share',round(top[0][1]/n,4) if top else 0)
    print(' keys',keys)
