#!/bin/sh
cd /hive/protomega/work/omega-collapse/wt-tron-runtime
PY=/hive/protomega/work/omega-collapse/repo/.venv/bin/python
export PATH=/hive/protomega/work/omega-collapse/bin:$PATH HF_HOME=/hive/protomega/work/omega-collapse/repo/.venv/hf TMPDIR=/hive/protomega/work/omega-collapse/ptmp
export GC_V2_PYTHON=/hive/protomega/runtimes/goalchainer-v2-pymetta-native.2/src/.venv/bin/python
export WMTM_PATH=/hive/protomega/work/omega-collapse/deps/wmtm
rm -rf $TMPDIR/rt_tools_tron-runtime
echo "HEAD=$(../bin/git rev-parse HEAD) START=$(date -u +%T) GC_V2_PYTHON_exists=$(test -x $GC_V2_PYTHON && echo yes)"
env -u PYTHONPATH timeout 3600 $PY -m pytest -q -rs -p no:cacheprovider --durations=10 --basetemp=$TMPDIR/rt_tools_tron-runtime tools/gc_spike tools/health > ../rt_tools_tron-runtime.pytest.log 2>&1
echo "PYTEST_RC=$? END=$(date -u +%T)"
tail -25 ../rt_tools_tron-runtime.pytest.log
