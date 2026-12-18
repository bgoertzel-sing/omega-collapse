#!/bin/sh
# A1 Companion example (README "Needs and observed outcomes"), runtime venv python, output dir outside the runtime tree.
RT=/hive/protomega/runtimes/goalchainer-v2-pymetta-native.2
export TMPDIR=/hive/protomega/work/omega-collapse/ptmp
D=/hive/protomega/work/omega-collapse/rt_runs/a1_companion; rm -rf $D
cd $RT/src && echo "SRC_HEAD=$(/hive/protomega/work/omega-collapse/bin/git rev-parse HEAD) START=$(date -u +%T)"
env -u PYTHONPATH .venv/bin/python scripts/native-wheels.py check; echo CHECK_RC=$?
env -u PYTHONPATH .venv/bin/python examples/motivation/cycle.py companion --directory $D --inference-budget 1000000000 --timeout-seconds 600; echo COMPANION_RC=$? END=$(date -u +%T)
