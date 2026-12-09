# copy 400-round run dirs (excl rag_database) + logs into results/s1_oa_400, then SHA256SUMS
W=/hive/protomega/work/omega-collapse; O=$W/s1_oa_400; R=$W/wt-s1-oa-a0-400/results/s1_oa_400
mkdir -p $R/runs $R/logs
for r in A0_s0 A0_s1 canary_resume_r4; do mkdir -p $R/runs/$r; (cd $O/runs/$r && tar cf - --exclude=rag_database .) | (cd $R/runs/$r && tar xf -); done
cp $O/logs/*.log $O/queue.log $O/queue.sh $O/run_one.sh $O/audit_notes.txt $O/run_windows.sh $O/run_plot.sh $O/chain_after.sh $O/finalize_copy.sh $R/ 2>/dev/null; mv $R/*.log $R/logs/ 2>/dev/null
cp $O/windows_*.json $R/ 2>/dev/null; mkdir -p $R/failed; cp $O/failed/* $R/failed/ 2>/dev/null
cd $R && find . -type f ! -name SHA256SUMS | sort | xargs sha256sum > SHA256SUMS && du -sh $R
