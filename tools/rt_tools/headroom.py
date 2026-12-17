# usage: headroom.py MEMFILE NRUNS  -> per-run memory increment and 25%-headroom N (memory only)
import sys
rows=[list(map(int,l.split())) for l in open(sys.argv[1]) if l.strip()]
n=int(sys.argv[2]); total=15988
base=rows[0][1]; peak=max(r[1] for r in rows); minav=min(r[2] for r in rows)
per=(peak-base)/n
budget=0.75*total-base
print(f"base_used={base}MB peak_used={peak}MB min_avail={minav}MB per_run={per:.0f}MB N_mem(25% headroom)={int(budget//per)}")
