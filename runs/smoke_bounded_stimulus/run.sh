cd /hive/protomega/work/omega-collapse/wt-gate-seed3
for mode in on off; do
 rm -rf /hive/protomega/work/omega-collapse/smoke_bs/${mode}_200
 env -u PYTHONPATH PYTHONPATH=/hive/protomega/work/omega-collapse/wt-gate-seed3 PATH=/hive/protomega/work/omega-collapse/bin:$PATH TMPDIR=/hive/protomega/work/omega-collapse/tmp timeout 900 ../repo/.venv/bin/python scripts/smoke_bounded_stimulus.py $mode 200 /hive/protomega/work/omega-collapse/smoke_bs/${mode}_200 2>&1 | grep -v WARN > /hive/protomega/work/omega-collapse/smoke_bs/${mode}_200.out
 echo "$mode rc=$?" >> /hive/protomega/work/omega-collapse/smoke_bs/run.log
done
