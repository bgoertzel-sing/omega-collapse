#!/bin/sh
cd /hive/protomega/work/omega-collapse/wt-tron-runtime
PY=/hive/protomega/work/omega-collapse/repo/.venv/bin/python
export PATH=/hive/protomega/work/omega-collapse/bin:$PATH
export TMPDIR=/hive/protomega/work/omega-collapse/ptmp
export GC_V2_PYTHON=/hive/protomega/runtimes/goalchainer-v2-pymetta-native.2/src/.venv/bin/python
export WMTM_PATH=/hive/protomega/work/omega-collapse/deps/wmtm
OUT=/hive/protomega/work/omega-collapse/rt_runs/mock1
rm -rf $OUT; mkdir -p $OUT
echo "HEAD=$(../bin/git rev-parse HEAD) START=$(date -u +%T) $(date +%s)"
env PYTHONPATH=$PWD $PY tools/rt_tools/mock_stub.py --rounds 200 --seed 7 --core v2_native --out $OUT > $OUT/driver.log 2>&1
echo "MOCK_RC=$? END=$(date -u +%T) $(date +%s)"
env -u PYTHONPATH $PY tools/rt_tools/compare.py $OUT evidence/d2-controller/run200a_decisions.jsonl
