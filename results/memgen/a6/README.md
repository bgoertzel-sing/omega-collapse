# A6: the same replay twice gives the same numbers

Rerun after the overlay fix (83dde31, plants first); the earlier A6 files (end-placed overlay) are replaced.

    tools/memgen/run_replays.sh <dir> R_s0 200 .a
    tools/memgen/run_replays.sh <dir> R_s0 200 .b

Input: dev6 R_s0 transcript (first 200 records) with the plants in R_s0.plants.json; WMTM 65cb77a; flag off
(WMTM_WM_TURNOVER unset) and on (=1). Each read log: 183 reads, budget_trips 0, valid. Both tags ran while other full
replays used the same 4 CPUs.

| pair | sha256 of the read log (both runs, uncompressed) | cmp |
|---|---|---|
| off .a / .b | ad584efb41ef644ff157d7ceb2de147481f6a7e01f37d11b0ef609ed51d1c326 | identical |
| on .a / .b | f62566cd6e3090eead588191cc740aa2f4ce1560ff5701237c4bc6cdcf2f2f9c | identical |

Full-length repeat: R_s1, flag off, all 688 records (600 reads), run a second time concurrently with the A3 chains:
byte-identical to the A3 read log (cmp), sha256 745260fd0a2be37f59075fab50eb4a4ddfa0b0bcfdf5bd2b52b34212480d0d6b
(the log is ../a3/R_s1.off.json.gz).

The read logs are byte-identical, so every number scored from them is too. Files: *.json.gz (gzip -n), SHA256SUMS.
