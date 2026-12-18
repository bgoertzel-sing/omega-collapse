#!/bin/sh
# A3 capacity: N concurrent 200-round 3-agent mock runs (v2_native, StubSensors), N=1,2,3 in sequence.
cd /hive/protomega/work/omega-collapse/wt-tron-runtime
PY=/hive/protomega/work/omega-collapse/repo/.venv/bin/python
export PATH=/hive/protomega/work/omega-collapse/bin:$PATH TMPDIR=/hive/protomega/work/omega-collapse/ptmp
export GC_V2_PYTHON=/hive/protomega/runtimes/goalchainer-v2-pymetta-native.2/src/.venv/bin/python
export WMTM_PATH=/hive/protomega/work/omega-collapse/deps/wmtm
R=/hive/protomega/work/omega-collapse/rt_runs/cap
for N in ${NS:-1 2 3}; do
  D=$R/n$N; rm -rf $D; mkdir -p $D
  sh tools/rt_tools/memsample_cg.sh $D/mem.txt & SP=$!
  T0=$(date +%s); echo "N=$N START $(date -u +%T) oom_kill0=$(awk '/oom_kill/{print $2}' /sys/fs/cgroup/memory.events)"
  i=1; while [ $i -le $N ]; do
    ( s=$(date +%s); env PYTHONPATH=$PWD $PY tools/rt_tools/mock_stub.py --rounds 200 --seed 7 --core v2_native --out $D/run$i > $D/run$i.log 2>&1; echo "run$i rc=$? wall_s=$(( $(date +%s)-s ))" >> $D/walls.txt ) &
    i=$((i+1)); done
  while [ $(wc -l < $D/walls.txt 2>/dev/null || echo 0) -lt $N ]; do sleep 5; done
  touch $D/mem.txt.stop; sleep 6
  echo "N=$N END $(date -u +%T) total_s=$(( $(date +%s)-T0 )) oom_kill=$(awk '/oom_kill/{print $2}' /sys/fs/cgroup/memory.events)"; cat $D/walls.txt
  awk 'NR==1||$2>a{a=$2} NR==1||$4<m{m=$4} $7>r{r=$7} $8>d{d=$8} $5>l{l=$5} END{print "max_cg_anon_MB="a, "min_MemAvailable_MB="m, "max_sum_runner_rss_MB="r, "max_sum_driver_rss_MB="d, "max_load1="l}' $D/mem.txt
  for i in $(seq 1 $N); do env -u PYTHONPATH $PY tools/rt_tools/compare.py $D/run$i evidence/d2-controller/run200a_decisions.jsonl 2>&1 | tail -2; done
done
echo A3_DONE
