# waits for serial queue to finish, then windows (metered) then plot. Serial; never prints key.
O=/hive/protomega/work/omega-collapse/s1_oa_400
until grep -q "queue done" $O/queue.log; do sleep 30; done
grep -q '"rounds_done": 400' $O/runs/A0_s1/gate.json || { echo "$(date -u +%H:%M:%S) A0_s1 gate not 400 - chain stop" >> $O/queue.log; exit 1; }
sh $O/run_windows.sh windows_400
grep -q "windows_400 rc=0" $O/queue.log || exit 1
sh $O/run_plot.sh $O/windows_400.json $O/plot_400
