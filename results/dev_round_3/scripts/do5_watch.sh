#!/bin/bash
# Do5 watcher: after each Do4 run exits, write its health table and summary
cd /home/omegarunner/work/dev3_runs
for r in D2_s0 R_s0 D2_s1 R_s1; do
  until grep -q "^$r exit" do4/runs.status; do sleep 60; done
  ./health.sh $r > do5_health_$r.log 2>&1
  python3 mk_summary.py do5_summary_$r.json $r > do5_sum_$r.log 2>&1
  echo "$r do5 done $(date -u +%H:%M)" >> do5_watch.status
done
