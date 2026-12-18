#!/bin/sh
# Do4 health tables vs B replay @68bbfee (dev3_runs/b_replay)
cd /home/omegarunner/work/oc-dev3
export HF_HOME=/home/omegarunner/work/oc-sensor/.venv/hf HF_HUB_OFFLINE=1 TMPDIR=/tmp PYTHONPATH=/home/omegarunner/work/oc-dev3
B=/home/omegarunner/work/dev3_runs/b_replay
for r in "$@"; do
  echo "== $r $(date -u +%H:%M:%S)"
  nice -n 5 env /home/omegarunner/work/oc-sensor/.venv/bin/python -m tools.health.table /home/omegarunner/work/dev3_runs/do4/$r --b $B/B_s0 $B/B_s1 $B/B_s2 --json /home/omegarunner/work/dev3_runs/do4/$r.health_table.json
  echo "exit $? $r"
done
echo ALLDONE
