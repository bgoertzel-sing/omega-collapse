# usage: run_windows.sh RUNID -- frozen A0 windows on both 400-round runs, metered, shared cache. Never prints key.
W=/hive/protomega/work/omega-collapse; O=$W/s1_oa_400
cd $W/wt-s1-oa-a0-400; export PATH=$W/bin:$PATH TMPDIR=/tmp
env PYTHONPATH=$W/wt-s1-oa-a0-400 $W/repo/.venv/bin/python scripts/s1_oa_windows.py --key-file /hive/protomega/secrets/openai_key --ledger $W/s1_oa/spend_ledger.json --cache $W/s1_oa/cache --run-id $1 $O/runs/A0_s0 $O/runs/A0_s1 > $O/$1.json 2> $O/$1.err
echo "$(date -u +%H:%M:%S) $1 rc=$?" >> $O/queue.log
