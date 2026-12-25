#!/bin/sh
# A1 table: all six 200-round runs, every 10 rounds, then the 1 s peaks; refuses runs that have not finished
# usage: sh results/harness_memory/final_tables.sh  (PYTHON and TABLE can be set)
cd "$(dirname "$0")" || exit 1
PYTHON=${PYTHON:-python3}; TABLE=${TABLE:-../../tools/harness_memory/table.py}
for r in base200 trim200 fix200 fix2_200 fix3_200 fix4_200; do [ -s $r.tsv.peak.json ] || { echo "$r not finished, no table"; exit 1; }; done
$PYTHON "$TABLE" unfixed=base200.tsv settings=trim200.tsv fix12=fix200.tsv fix123=fix2_200.tsv fix1234=fix3_200.tsv fix12345=fix4_200.tsv || exit 1
echo; for r in base200 trim200 fix200 fix2_200 fix3_200 fix4_200; do echo "$r $(cat $r.tsv.peak.json)"; done
