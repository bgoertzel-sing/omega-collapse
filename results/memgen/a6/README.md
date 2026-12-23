# A6: the same replay twice gives the same numbers

Command (each tag once; tag .a ran alone, tag .b ran while two other full replays used the same 4 CPUs, load ~5.5):

    tools/memgen/run_replays.sh <dir> R_s0 200 .a
    tools/memgen/run_replays.sh <dir> R_s0 200 .b

Input: dev6 R_s0 transcript (first 200 records) with the plants in R_s0.plants.json; WMTM 65cb77a;
flag off (WMTM_WM_TURNOVER unset) and on (=1). Each read log: 183 reads, budget_trips 0, valid.

| pair | sha256 of the read log (both runs) | cmp |
|---|---|---|
| off .a / .b | e1fda34cbd6e0457535f15399ce7990f41216cf8a2b56d5c0d0b1ebb0bf4a8ee | identical |
| on .a / .b | 27d2841f3cb172662994ac4223226b597abdf84323354bdad93878dfdb0e10ab | identical |

The read logs are byte-identical, so every number scored from them is too. Files: *.json.gz (gzip -n), SHA256SUMS.
A full-length repeat (R_s1, flag off, 688 records) is compared with the A3 log in ../a3/README.md.
