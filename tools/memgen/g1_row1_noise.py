# Row 1: how eta^2 behaves with sample size when move kind has NO effect (6 kinds): expected value = (k-1)/(N-1);
# and the chance that >=3 of 5 needs reach .10 by noise alone, for the main turns each group size gives.
# Simulated data only. Run: python tools/memgen/g1_row1_noise.py
import numpy as np
rng=np.random.default_rng(0); k=6
for agents in (2,3,5):
    for runs in (1,2):
        for rounds in (100,200):
            N=agents*rounds*runs; g=rng.integers(0,k,(4000,N)); x=rng.standard_normal((4000,N))
            m=x.mean(1,keepdims=True); ssb=np.zeros(4000)
            for j in range(k):
                M=g==j; n=M.sum(1); ssb+=n*((x*M).sum(1)/np.maximum(n,1)-m[:,0])**2
            e=ssb/((x-m)**2).sum(1); p=(e>=.10).mean()
            print(agents,'agents',runs,'runs',rounds,'rounds N',N,'null mean eta2 %.4f'%e.mean(),'95%% %.4f'%np.quantile(e,.95),'P(eta2>=.10) %.5f'%p)
