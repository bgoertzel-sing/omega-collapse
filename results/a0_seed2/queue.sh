# Serial. Canary (seed 99, 2 rounds, exact production path) must give gate ok + rounds_done 2 + 40-hex commit; then A0 seed 2, 400 rounds fresh.
W=/hive/protomega/work/omega-collapse; O=$W/a0_seed2
echo "$(date -u +%H:%M:%S) queue start ledger=$(grep -o '"total_usd": [0-9.]*' $W/s1_oa/spend_ledger.json | tail -1)" >> $O/queue.log
for r in canary_A0_r2 A0_s2; do [ -e $O/runs/$r ] && { echo "$(date -u +%H:%M:%S) $r exists - stop" >> $O/queue.log; exit 1; }; done
sh $O/run_one.sh canary_A0_r2 A0 99 2 || { echo "$(date -u +%H:%M:%S) CANARY FAILED - stop" >> $O/queue.log; exit 1; }
G=$O/runs/canary_A0_r2
grep -q '"status": "ok"' $G/gate.json && grep -q '"rounds_done": 2' $G/gate.json && grep -q '"commit": "[0-9a-f]\{40\}"' $G/flags.json || { echo "$(date -u +%H:%M:%S) CANARY gate/rounds/commit not ok - stop" >> $O/queue.log; exit 1; }
sh $O/run_one.sh A0_s2 A0 2 400
echo "$(date -u +%H:%M:%S) queue done" >> $O/queue.log
