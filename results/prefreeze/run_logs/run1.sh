#!/bin/bash
# usage: run1.sh ARM SEED ROUNDS NAME  (prefreeze DS pilot; same settings as dev6 do3 run1.sh: 512 max tokens, pilot topic, bge; code = oc-pf HEAD)
cd /home/omegarunner/work/oc-pf
RT=/home/omegarunner/runtimes/goalchainer-v2-pymetta-native.2
D=/home/omegarunner/work/pf_runs
git rev-parse HEAD > $D/$4.commit
env -u PYTHONPATH PYTHONPATH=$PWD TMPDIR=/tmp HF_HOME=/home/omegarunner/work/oc-sensor/.venv/hf HF_HUB_OFFLINE=1 GC_V2_PYTHON=$RT/src/.venv/bin/python WMTM_PATH=/home/omegarunner/work/deps/wmtm ../oc-sensor/.venv/bin/python -m tools.manifest.manifest --check results/s2_ready/manifest.json > $D/$4.manifest 2>&1 || { echo "$4 MANIFEST FAIL" >> $D/runs.status; exit 2; }
env -u PYTHONPATH PYTHONPATH=$PWD TMPDIR=/tmp HF_HOME=/home/omegarunner/work/oc-sensor/.venv/hf HF_HUB_OFFLINE=1 GC_V2_PYTHON=$RT/src/.venv/bin/python WMTM_PATH=/home/omegarunner/work/deps/wmtm /usr/bin/time -v ../oc-sensor/.venv/bin/python -m omega_harness.s1_run --arm $1 --seed $2 --rounds $3 --out $D/$4 --max-tokens 512 --topic "$(cat results/s2_ready/pilot_topic.txt)" > $D/$4.log 2>&1
echo "$4 exit $?" >> $D/runs.status
python3 tools/launcher/check_run.py $D/$4 $1 $3 > $D/$4.check 2>&1; echo "$4 check $?" >> $D/runs.status
