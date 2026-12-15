# windows (frozen A0 stats + 40-interval curve) for A0_s0/s1 (cached) + A0_s2, metered, shared cache/ledger. Never prints key.
W=/hive/protomega/work/omega-collapse; O=$W/a0_seed2; R=$W/wt-gate-seed3/results/s1_oa_400/runs
cd $W/wt-gate-seed3; export PATH=$W/bin:$PATH TMPDIR=/tmp
env PYTHONPATH=$W/wt-gate-seed3 $W/repo/.venv/bin/python scripts/s1_oa_windows.py --key-file /hive/protomega/secrets/openai_key --ledger $W/s1_oa/spend_ledger.json --cache $W/s1_oa/cache --run-id windows_3seeds $R/A0_s0 $R/A0_s1 $O/runs/A0_s2 > $O/windows_3seeds.json 2> $O/windows_3seeds.err
echo "$(date -u +%H:%M:%S) windows_3seeds rc=$?" >> $O/queue.log
