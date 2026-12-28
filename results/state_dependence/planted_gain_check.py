"""Why is measured G above the planted gain? Shifted states only; never touches real states against outcomes."""
import sys, os, json
D=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,D)
import numpy as np, core as C, run as R
metas=json.load(open(D+"/inputs.json"))["runs"]
runs,_=R.load(sys.argv[1],sys.argv[2],metas)   # WORK, embedding cache
pr=C.Problem(C.scaled(runs)); rs=pr.runs
for gi,gain in enumerate(R.GAINS):
    if not gain: continue
    rows=[]
    for k in range(40):
        rng=np.random.default_rng([R.SEED,gi,k])
        S=C.shift_states([r["s"] for r in rs],rng); w=C.random_weights(rng); Y,a=C.plant(pr,S,w,gain)
        X=np.vstack([np.hstack([t,s]) for t,s in zip(pr.timepart,S)])
        beta=np.linalg.lstsq(X,np.concatenate([r["y"] for r in rs]),rcond=None)[0]
        Tm=[np.c_[np.ones(len(r["t"])),r["t"]] for r in rs]
        c=np.linalg.lstsq(np.vstack(Tm),np.concatenate([s[:,0] for s in S]),rcond=None)[0]
        XX=[np.hstack([tp,s]+[o*s[:,[j]] for j in range(3)]) for tp,s,o in zip(pr.timepart,S,pr.onehot)]
        out=[]
        for i,r in enumerate(rs):
            tr=[q for q in range(len(rs)) if rs[q]["fold"]!=r["fold"]]
            g=sum(XX[q].T@XX[q] for q in tr); xy=sum(XX[q].T@Y[q] for q in tr)
            pf=pr._predict(C._solve(g,xy,pr.fixed_cols),r,S[i],False); ps=pr._predict(C._solve(g,xy,pr.state_cols),r,S[i],True)
            F=pr._predict(beta,r,S[i],False); mu=F+a*S[i][:,[0]]*w; n=np.arange(len(mu))
            pick=lambda m: np.where(r["adm"],m,-np.inf).argmax(1)
            v=lambda m: mu[n,pick(m)].mean()
            vf,vs=C.policy_value(pf,pf,r,Y[i])[0],C.policy_value(ps,pf,r,Y[i])[0]
            out.append([v(mu)-v(F+a*(Tm[i]@c)[:,None]*w), v(ps)-v(pf), vs-vf, v(F+a*(Tm[i]@c)[:,None]*w)-v(pf), v(mu)-v(ps)])
        rows.append(np.mean(out,0))
    m=np.mean(rows,0); se=np.std(rows,0,ddof=1)/len(rows)**.5
    print(gain,"best-vs-best %.3f | learned true gain %.3f | measured G %.3f | fixed regret %.3f | state regret %.3f"%tuple(m),"| se",se.round(3),flush=True)
