# S1-DS orchestrator v2 (14:25): SERIAL (1 run at a time) after OOM at 2 parallel (cgroup 8GiB shared w/ other bots). Output on disk, not tmpfs.
W=/hive/protomega/work/omega-collapse
cd $W/repo
export PATH=$W/bin:$PATH HF_HOME=$PWD/.venv/hf TMPDIR=$W/tmpbase HF_HUB_OFFLINE=1
T="How do migratory birds find their way?"
LOG=$W/pilot_queue.log; S=$W/smoke
one() {  # arm seed rounds outdir
  env -u PYTHONPATH .venv/bin/python -m omega_harness.s1_run --arm $1 --seed $2 --rounds $3 --out $4 --topic "$T" > $4.log 2>&1
  rc=$?; echo "$(date -u +%H:%M:%S) done $1 s$2 r$3 rc=$rc oom=$(grep oom_kill /sys/fs/cgroup/memory.events)" >> $LOG
}
echo "$(date -u +%H:%M:%S) start v2 serial" >> $LOG
while [ -d /proc/3526852 ]; do sleep 15; done
for a in D A B P; do [ -f $W/HOLD ] && { echo "$(date -u +%H:%M:%S) HOLD" >> $LOG; exit 0; }; one $a 0 10 $S/${a}_s0; done
ok=1
for a in A0 A B P D; do grep -q '"status": "ok"' $S/${a}_s0/flags.json 2>/dev/null && grep -q '"rounds_done": 10' $S/${a}_s0/gate.json 2>/dev/null || { ok=0; echo "smoke fail $a" >> $LOG; }; done
echo "$(date -u +%H:%M:%S) smoke_ok=$ok" >> $LOG
[ $ok = 1 ] || exit 1
P=$W/pilot; mkdir -p $P
for x in "A0 0" "D 0" "B 0" "P 0" "A 0" "A0 1" "D 1" "B 1" "P 1" "A 1"; do
  [ -f $W/HOLD ] && { echo "$(date -u +%H:%M:%S) HOLD" >> $LOG; exit 0; }
  one $x 200 $P/$(echo $x | sed 's/ /_s/')
done
echo "$(date -u +%H:%M:%S) pilot_all_done" >> $LOG
