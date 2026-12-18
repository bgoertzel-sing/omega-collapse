# Seeds0-2 scoring + decide(): combined symlink dir runs_all (s0-1 from s1_oa_arms, s2 from s1_seed2). Run ONLY after A_s2 END + check_run ok and seed2 judge done. Cap 55.33 (order), reserve 2. Key never printed. Shared embed cache -> s0/s1 re-scoring ~free.
W=/hive/protomega/work/omega-collapse; S=$W/s1_seed2/score
cd $W/wt-third-seed; export TMPDIR=$W/tmp
env -u PYTHONPATH timeout 3600 $W/repo/.venv/bin/python results/s1_oa_arms/score_decide.py --runs-dir $S/runs_all --out $S/score_decide.json --key-file /hive/protomega/secrets/openai_key --ledger $W/s1_oa/spend_ledger.json --run-id score_s1_seed2 --cap 55.33 --reserve 2 > $S/score_decide.log 2>&1
echo "$(date -u +%H:%M:%S) score_decide rc=$?" >> $S/score_decide.log
