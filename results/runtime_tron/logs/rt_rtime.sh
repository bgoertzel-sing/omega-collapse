#!/bin/sh
# Time one s1_run R mock v2_native seed7 20-round subprocess (exact test cmd, PYTHONHASHSEED=0), main then runtime, serial, no timeout.
PY=/hive/protomega/work/omega-collapse/repo/.venv/bin/python
export PATH=/hive/protomega/work/omega-collapse/bin:$PATH HF_HOME=/hive/protomega/work/omega-collapse/repo/.venv/hf TMPDIR=/hive/protomega/work/omega-collapse/ptmp
export GC_V2_PYTHON=/hive/protomega/runtimes/goalchainer-v2-pymetta-native.2/src/.venv/bin/python
export WMTM_PATH=/hive/protomega/work/omega-collapse/deps/wmtm PYTHONHASHSEED=0
for wt in wt-main-rt wt-tron-runtime; do
  cd /hive/protomega/work/omega-collapse/$wt
  OUT=$TMPDIR/rtime_$wt/run; rm -rf $TMPDIR/rtime_$wt
  S=$(date +%s); echo "== $wt HEAD=$(../bin/git rev-parse --short HEAD) START=$(date -u +%T) load=$(cut -d' ' -f1-3 /proc/loadavg)"
  PYTHONPATH=$PWD $PY -m omega_harness.s1_run --mock v2_native --mock-memory recency --arm R --seed 7 --rounds 20 --out $OUT --topic "How do migratory birds find their way?" > $TMPDIR/rtime_$wt.out 2>&1
  echo "rc=$? wall_s=$(( $(date +%s)-S )) END=$(date -u +%T) load=$(cut -d' ' -f1-3 /proc/loadavg)"
  PYTHONPATH=$PWD:$PWD/tests $PY -c "import s1_mock,sys;print('digest20',s1_mock.run_digest(sys.argv[1],rounds=20)['digest'])" $OUT
  tail -3 $TMPDIR/rtime_$wt.out
done
