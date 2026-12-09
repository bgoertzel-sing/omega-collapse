# usage: run_plot.sh IN.json OUT_PREFIX -- table + curve (exploratory); matplotlib from pyextra
W=/hive/protomega/work/omega-collapse
cd $W/wt-s1-oa-a0-400 && PYTHONPATH=$W/pyextra $W/venv/bin/python scripts/s1_oa_plot.py $1 $2 > $2.plot.log 2>&1
echo "$(date -u +%H:%M:%S) plot $2 rc=$?" >> $W/s1_oa_400/queue.log
