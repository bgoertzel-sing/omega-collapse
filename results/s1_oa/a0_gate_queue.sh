# A0 gate: A0_s0 then A0_s1, 200 rounds, serial (cgroup 8 GiB). Only after canary_A0b passed gate.json.
W=/hive/protomega/work/omega-collapse/s1_oa
echo "$(date -u +%H:%M:%S) A0 gate queue start" >> $W/queue.log
sh $W/run_one.sh A0_s0 A0 0 200
sh $W/run_one.sh A0_s1 A0 1 200
echo "$(date -u +%H:%M:%S) A0 gate queue done" >> $W/queue.log
