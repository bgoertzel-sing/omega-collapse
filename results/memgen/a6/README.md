# A6: the same replay twice gives the same numbers

Rerun with replay code b7512f3 (one-to-one mapping after review 1, line-based shown after answer 3); earlier A6 files
are replaced.

    tools/memgen/run_replays.sh <dir> R_s0 200 .a
    tools/memgen/run_replays.sh <dir> R_s0 200 .b

Input: dev6 R_s0 transcript (first 200 records) with the plants in R_s0.plants.json; WMTM 65cb77a; flag off
(WMTM_WM_TURNOVER unset) and on (=1). Each read log: 183 reads, budget_trips 0, valid. Both tags ran while other full
replays used the same 4 CPUs.

| pair | sha256 of the read log (both runs, uncompressed) | cmp |
|---|---|---|
| off .a / .b | 24c4e696c6c3747b33bb63c5815e2698e0423334c7add852f4c685ddf2c2c874 | identical |
| on .a / .b | fb9bb345a01d3bb6c19af8d72054831768d48b46a1d4c3045e3f75a145896bf2 | identical |

Full-length repeat: R_s1, flag off, all 688 records (600 reads), run a second time concurrently with the A3 replays:
byte-identical to the A3 read log (cmp), sha256 bce2b42f777a7b5de55ba768a5b24fb9aa7fa0c3954a8dc29c09a0f46a873cb3
(the log is ../a3/R_s1.off.json.gz).

The read logs are byte-identical, so every number scored from them is too. Files: *.json.gz (gzip -n), SHA256SUMS.
