# usage: run_one.sh NAME ARM SEED ROUNDS [--resume]  -- production path omega_harness.s1_oa from wt-s1-oa-a0-400, shared S1-OA ledger, cap 40 reserve 2. Never prints the key.
W=/hive/protomega/work/omega-collapse; O=$W/s1_oa_400; KEY=/hive/protomega/secrets/openai_key
cd $W/wt-s1-oa-a0-400; export PATH=$W/bin:$PATH TMPDIR=/tmp
env -u PYTHONPATH $W/repo/.venv/bin/python -m omega_harness.s1_oa --arm $2 --seed $3 --rounds $4 $5 --out $O/runs/$1 --key-file $KEY --ledger $W/s1_oa/spend_ledger.json --cap 40 --reserve 2 > $O/logs/$1.log 2>&1
rc=$?; echo "$(date -u +%H:%M:%S) $1 rc=$rc $(tail -1 $O/logs/$1.log | cut -c1-250)" >> $O/queue.log; exit $rc
