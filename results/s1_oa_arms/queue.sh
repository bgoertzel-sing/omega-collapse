# serial S1-OA arms queue (t-2026-12-14-omega-collapse-s1-oa-arms). Never prints the key.
# Projected-cap check before each run: ledger total + PROJ > CAP -> BLOCK and stop. Failure -> stop (no re-runs).
W=/hive/protomega/work/omega-collapse; Q=$W/s1_oa_arms; L=$W/s1_oa/spend_ledger.json; CAP=40; PROJ=${PROJ:-3.5}
KEY=/hive/protomega/secrets/openai_key; TOPIC="How do migratory birds find their way?"
cd $W/wt-s1-oa-arms; export PATH=$W/bin:$PATH TMPDIR=$W/tmp HF_HOME=$W/repo/.venv/hf
for spec in ${QUEUE:-D:0 B:0 P:0 D:1 B:1 P:1}; do
  arm=${spec%%:*}; s=${spec##*:}; name=${arm}_s$s; [ $arm = D ] && name=Dthin_s$s
  [ -f $Q/runs/$name/flags.json ] && { echo "$(date -u +%T) $name exists, skip" >> $Q/queue.log; continue; }
  tot=$(python3 -c "import json;print(json.load(open('$L'))['total_usd'])")
  if python3 -c "import sys;sys.exit(0 if $tot+$PROJ>$CAP-2 else 1)"; then echo "$(date -u +%T) BLOCK before $name: ledger $tot + proj $PROJ > cap $CAP - reserve 2 (meter stops at 38)" >> $Q/queue.log; exit 3; fi
  echo "$(date -u +%T) START $name ledger=$tot" >> $Q/queue.log
  env -u PYTHONPATH $W/repo/.venv/bin/python -m omega_harness.s1_oa --arm $arm --seed $s --rounds 200 --topic "$TOPIC" \
     --out $Q/runs/$name --key-file $KEY --ledger $L --cap $CAP --reserve 2 > $Q/logs/$name.log 2>&1
  rc=$?; tot2=$(python3 -c "import json;print(json.load(open('$L'))['total_usd'])")
  echo "$(date -u +%T) END $name rc=$rc ledger=$tot2" >> $Q/queue.log
  python3 $Q/check_run.py $Q/runs/$name $arm >> $Q/queue.log 2>&1 || { echo "$(date -u +%T) STOP: $name failed check" >> $Q/queue.log; exit 4; }
done
echo "$(date -u +%T) QUEUE DONE" >> $Q/queue.log
