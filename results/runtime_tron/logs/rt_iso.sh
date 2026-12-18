#!/bin/sh
# Isolated rerun of rt_full4 F1-F2 on main and runtime, serial, no wrapper timeout.
PY=/hive/protomega/work/omega-collapse/repo/.venv/bin/python
export PATH=/hive/protomega/work/omega-collapse/bin:$PATH HF_HOME=/hive/protomega/work/omega-collapse/repo/.venv/hf TMPDIR=/hive/protomega/work/omega-collapse/ptmp
export GC_V2_PYTHON=/hive/protomega/runtimes/goalchainer-v2-pymetta-native.2/src/.venv/bin/python
export WMTM_PATH=/hive/protomega/work/omega-collapse/deps/wmtm
while [ -d /proc/1953737 ]; do sleep 30; done
echo "MAIN4_GONE $(date -u +%T)"
for wt in wt-main-rt wt-tron-runtime; do
  cd /hive/protomega/work/omega-collapse/$wt
  rm -rf $TMPDIR/iso_$wt
  echo "== $wt HEAD=$(../bin/git rev-parse --short HEAD) START=$(date -u +%T) load=$(cut -d' ' -f1-3 /proc/loadavg)"
  env -u PYTHONPATH $PY -m pytest -q -rs -p no:cacheprovider --durations=5 --basetemp=$TMPDIR/iso_$wt tests/test_s1_run_arms.py tests/test_arm_r.py -k 'test_dthin_output_byte_identical_to_base or test_r_mock_first_20_rounds_same_digest_under_two_hash_seeds' 2>&1 | tail -25
  echo "== $wt END=$(date -u +%T)"
done
