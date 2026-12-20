#!/bin/sh
# Usage: sh post_run.sh RUN. Wait for RUN to finish, then health table + gate check (no LLM calls).
R=$1
cd /home/omegarunner/work/dev6_runs
until grep -q "^$R exit" do3/runs.status; do sleep 60; done
grep "^$R exit" do3/runs.status
sh health.sh $R > do3/health_$R.log 2>&1
cd /home/omegarunner/work/oc-dev6 && env -u PYTHONPATH HF_HOME=/home/omegarunner/work/oc-sensor/.venv/hf HF_HUB_OFFLINE=1 PYTHONPATH=. nice -n 5 ../oc-sensor/.venv/bin/python ../dev6_runs/do3/gate_check.py ../dev6_runs/do3/$R $( [ -f ../dev6_runs/do3/$R/d2/controller_log.jsonl ] && echo ../dev6_runs/do3/$R/d2/controller_log.jsonl ) > ../dev6_runs/do3/$R.gate_check.log 2>&1
echo "POST_$R DONE $(date -u +%H:%M:%S)"
