import json,sys,collections
K=['develop_neglected','connect_clusters','predict','objection','revive_stale','far_recall']
for r in sys.argv[1:]:
    pf=json.load(open(r+'/flags.json'))['provider_flags']
    st=pf.get('d2_status') or pf.get('drive_status') or {}
    s=collections.Counter(); a=collections.Counter()
    for ag,v in st.items():
        if not isinstance(v,dict): continue
        for k,n in (v.get('samples') or {}).items(): s[k]+=n.get('novelty',0) if isinstance(n,dict) else 0
        for k,n in (v.get('attempts_by_kind') or {}).items(): a[k]+=n
    print(r,'samples',[s[k] for k in K],'sum',sum(s.values()),'| attempts',[a[k] for k in K],'sum',sum(a.values()))
