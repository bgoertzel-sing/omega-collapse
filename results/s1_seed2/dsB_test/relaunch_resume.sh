#!/bin/sh
# relaunch dsB batch after deliberate kill of dsB_2; dsB_1 should SKIP, dsB_2 resumes, dsB_3 runs
cd /hive/protomega/work/omega-collapse/wt-third-seed
export PATH=/hive/protomega/work/omega-collapse/bin:$PATH TMPDIR=/hive/protomega/work/omega-collapse/tmp HF_HOME=/hive/protomega/work/omega-collapse/repo/.venv/hf GC_V2_PYTHON=/hive/protomega/work/omega-collapse/repo/.venv/bin/python
nohup env -u PYTHONPATH $GC_V2_PYTHON -m tools.launcher.launcher --jobs /hive/protomega/work/omega-collapse/dsB_test/jobs.json --out-root /hive/protomega/work/omega-collapse/dsB_test/runs --n 2 --ledger /hive/protomega/work/omega-collapse/s1_oa/spend_ledger.json --key-file "/hive/protomega/secrets/openai_key" --cap-total 55.33 --score-reserve 2 --status-every 300 --resume dsB_2 > /hive/protomega/work/omega-collapse/dsB_test/launcher_resume.log 2>&1 &
echo $! > /hive/protomega/work/omega-collapse/dsB_test/launcher_resume.pid
