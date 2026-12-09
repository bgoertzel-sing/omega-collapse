# usage: run_one.sh NAME ARM SEED ROUNDS [TOPIC]   -- production path s1_oa, shared ledger, cap 40 reserve 2. Never prints the key.
W=/hive/protomega/work/omega-collapse; O=$W/s1_oa; KEY=/hive/protomega/secrets/openai_key
cd $W/wt-s1-openai; export PATH=$W/bin:$PATH TMPDIR=/tmp
T=""; [ -n "$5" ] && T="--topic $5"
env -u PYTHONPATH $W/repo/.venv/bin/python -m omega_harness.s1_oa --arm $2 --seed $3 --rounds $4 $T --out $O/runs/$1 --key-file $KEY --ledger $O/spend_ledger.json --cap 40 --reserve 2 > $O/logs/$1.log 2>&1
echo "$(date -u +%H:%M:%S) $1 rc=$? $(tail -1 $O/logs/$1.log | cut -c1-250)" >> $O/queue.log
