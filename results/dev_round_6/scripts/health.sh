#!/bin/sh
# Round-6 health tables vs B replay at oc-dev6 HEAD (dev6_runs/b_replay)
cd /home/omegarunner/work/oc-dev6
export HF_HOME=/home/omegarunner/work/oc-sensor/.venv/hf HF_HUB_OFFLINE=1 TMPDIR=/tmp PYTHONPATH=/home/omegarunner/work/oc-dev6
B=/home/omegarunner/work/dev6_runs/b_replay
for r in "$@"; do
  echo "== $r $(date -u +%H:%M:%S)"
  nice -n 5 env /home/omegarunner/work/oc-sensor/.venv/bin/python -m tools.health.table /home/omegarunner/work/dev6_runs/do3/$r --b $B/B_s0 $B/B_s1 $B/B_s2 --json /home/omegarunner/work/dev6_runs/do3/$r.health_table.json
  echo "exit $? $r"
done
echo ALLDONE
