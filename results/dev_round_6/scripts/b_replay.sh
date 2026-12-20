#!/bin/sh
cd /home/omegarunner/work/oc-dev6
export HF_HOME=/home/omegarunner/work/oc-sensor/.venv/hf HF_HUB_OFFLINE=1 TMPDIR=/tmp PYTHONPATH=/home/omegarunner/work/oc-dev6
T=results/s1_ds/transcripts
nice -n 5 /home/omegarunner/work/oc-sensor/.venv/bin/python -m tools.health.replay_b $T/B_s0 $T/B_s1 $T/B_s2 --out /home/omegarunner/work/dev6_runs/b_replay --cache /home/omegarunner/work/health_cache
echo "exit $?"
