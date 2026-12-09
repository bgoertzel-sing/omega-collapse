# Serial, resume path. Sources in s1_oa/runs are copied (cp -a) and never modified.
# Canary: copy of canary_A0b (seed 99, 2 rounds) resumed to 4 through the exact production path; must give gate ok, rounds_done 4, commit sha.
W=/hive/protomega/work/omega-collapse; O=$W/s1_oa_400; S=$W/s1_oa/runs
echo "$(date -u +%H:%M:%S) queue start" >> $O/queue.log
[ -e $O/runs/canary_resume_r4 ] && { echo "$(date -u +%H:%M:%S) target exists - stop" >> $O/queue.log; exit 1; }; cp -a $S/canary_A0b $O/runs/canary_resume_r4
sh $O/run_one.sh canary_resume_r4 A0 99 4 --resume || { echo "$(date -u +%H:%M:%S) CANARY FAILED - stop" >> $O/queue.log; exit 1; }
G=$O/runs/canary_resume_r4
grep -q '"status": "ok"' $G/gate.json && grep -q '"rounds_done": 4' $G/gate.json && grep -q '"commit": "[0-9a-f]\{40\}"' $G/flags.json || { echo "$(date -u +%H:%M:%S) CANARY gate/rounds/commit not ok - stop" >> $O/queue.log; exit 1; }
for s in 0 1; do
  [ -e $O/runs/A0_s$s ] && { echo "$(date -u +%H:%M:%S) A0_s$s exists - stop" >> $O/queue.log; exit 1; }; cp -a $S/A0_s$s $O/runs/A0_s$s
  sh $O/run_one.sh A0_s$s A0 $s 400 --resume
done
echo "$(date -u +%H:%M:%S) queue done" >> $O/queue.log
