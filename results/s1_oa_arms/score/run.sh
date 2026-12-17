# S1-OA arms real scoring + decide(); waits for A_s1 END + check_run ok in queue/par log. Key never printed. cap 50 (cos 12-15 21:39).
W=/hive/protomega/work/omega-collapse; Q=$W/s1_oa_arms; S=$Q/score
until grep -q "END A_s1" $Q/queue.log $Q/logs/par_A1.out 2>/dev/null; do sleep 30; done
sleep 20; grep -q "A_s1 failed check" $Q/queue.log && { echo "A_s1 failed check, not scoring" >> $S/score_decide.log; exit 1; }
cd $W/wt-s1-oa-arms; export TMPDIR=$W/tmp
env -u PYTHONPATH timeout 3600 $W/repo/.venv/bin/python results/s1_oa_arms/score_decide.py --runs-dir $Q/runs --out $S/score_decide.json --key-file /hive/protomega/secrets/openai_key --ledger $W/s1_oa/spend_ledger.json --run-id score_s1_oa_arms --cap 50 > $S/score_decide.log 2>&1
echo "$(date -u +%H:%M:%S) score_decide rc=$?" >> $S/score_decide.log
