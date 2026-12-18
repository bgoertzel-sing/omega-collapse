#!/bin/bash
# Do4: 4 x 200 rounds, at most 3 at once (order: 2-3 at once)
cd /home/omegarunner/work/dev3_runs/do4
printf "D2 0 200 D2_s0\nR 0 200 R_s0\nD2 1 200 D2_s1\nR 1 200 R_s1\n" | xargs -P 3 -L 1 ./run1.sh
echo "queue done $(date -u +%H:%M)" >> runs.status
