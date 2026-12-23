# A3: recency and recall on the dev6 runs, flag off and on

Input: dev-round-6 transcripts R_s0, R_s1, D2g_s0, D2g_s1 (omega-collapse 7e4369c, results/dev_round_6/runs; extracted copy,
SHA256SUMS OK), all records; plants from tools/memgen/plant.py (overlay puts the planted fact and its callback first,
commit 83dde31). WMTM 65cb77a; flag off (WMTM_WM_TURNOVER unset) and on (=1). Dev data under the cos limit: recency and
relevant recall only, nothing by move kind.

Commands (2026-12-23, 04:47-06:09 UTC, two chains in parallel on 4 CPUs):

    tools/memgen/run_replays.sh <dir> <run>          # each of the four runs, full length
    PYTHONPATH=. python tools/memgen/score.py <dir>/{R_s0,R_s1,D2g_s0,D2g_s1}.{off,on}.json > scores.json
    python tools/memgen/s9_table.py scores.json > TABLE.md

Wall time per replay: flag off about 4-8 min, flag on about 25-40 min (from file times; two replays ran at once on 4 CPUs).
All 16 rows valid, budget_trips 0. Each run is scored twice: by the WMTM memory, and by the last-60-items window
(the reference whose recency is 1.0 by construction and which never holds a planted item from long ago).

Files: <run>.{off,on}.json.gz (read logs, gzip -n), <run>.plants.json, scores.json, TABLE.md, SHA256SUMS.
