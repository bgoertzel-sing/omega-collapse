# A0 400-round queue (t-2026-12-07-omega-collapse-s1-a0-plateau-v2). Serial; cgroup 8GiB (container); DeepSeek only.
# Fresh runs: vendored CONTINUE_MODE cannot resume exactly (RNG reseeded, run() refuses/rmtree used out dir, shared jsonl hooks not restored).
W=/hive/protomega/work/omega-collapse
cd $W/repo
export PATH=$W/bin:$PATH HF_HOME=$PWD/.venv/hf TMPDIR=/tmp
P=$W/a0_400; LOG=$P/queue.log
ds() { echo "$(date -u +%H:%M:%S) start A0 s$1 r$2 out=$3 oom=$(grep oom_kill /sys/fs/cgroup/memory.events)" >> $LOG
  env -u PYTHONPATH .venv/bin/python -m omega_harness.s1_run --arm A0 --seed $1 --rounds $2 --out $3 > $3.log 2>&1; rc=$?
  echo "$(date -u +%H:%M:%S) done A0 s$1 r$2 rc=$rc $(tail -1 $3.log | cut -c1-200) oom=$(grep oom_kill /sys/fs/cgroup/memory.events)" >> $LOG; return $rc; }
ds 0 3 $P/canary_A0_s0_r3 || { echo "$(date -u +%H:%M:%S) CANARY FAILED - stop" >> $LOG; exit 1; }
grep -q '"status": "ok"' $P/canary_A0_s0_r3/gate.json || { echo "$(date -u +%H:%M:%S) CANARY gate not ok - stop" >> $LOG; exit 1; }
ds 0 400 $P/A0_s0
ds 1 400 $P/A0_s1
echo "$(date -u +%H:%M:%S) ALL DONE" >> $LOG
