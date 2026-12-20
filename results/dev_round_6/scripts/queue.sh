#!/bin/bash
# dev-round-6 Do3: R and D2g seeds 0,1 x 200 rounds, at most 3 at once (code = oc-dev6 HEAD)
cd /home/omegarunner/work/dev6_runs/do3
printf "R 0 200 R_s0\nD2 0 200 D2g_s0\nR 1 200 R_s1\nD2 1 200 D2g_s1\n" | xargs -P 3 -L 1 ./run1.sh
echo "queue done $(date -u +%H:%M)" >> runs.status
