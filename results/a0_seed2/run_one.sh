# usage: run_one.sh NAME ARM SEED ROUNDS -- production path omega_harness.s1_oa from wt-gate-seed3 (base 78890ba), shared S1-OA ledger, cap 40 reserve 2. Never prints the key.
W=/hive/protomega/work/omega-collapse; O=$W/a0_seed2; KEY=/hive/protomega/secrets/openai_key
cd $W/wt-gate-seed3; export PATH=$W/bin:$PATH TMPDIR=/tmp HF_HOME=$W/repo/.venv/hf
env -u PYTHONPATH $W/repo/.venv/bin/python -m omega_harness.s1_oa --arm $2 --seed $3 --rounds $4 --out $O/runs/$1 --key-file $KEY --ledger $W/s1_oa/spend_ledger.json --cap 40 --reserve 2 > $O/logs/$1.log 2>&1
rc=$?; echo "$(date -u +%H:%M:%S) $1 rc=$rc $(tail -1 $O/logs/$1.log | cut -c1-250)" >> $O/queue.log; exit $rc
