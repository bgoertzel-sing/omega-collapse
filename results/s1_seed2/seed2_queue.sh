# Seed-2 queue (t-2026-12-17-omega-collapse-s1-third-seed-launcher). Key never printed. No re-runs.
# Task cap in code: ledger may not pass CAP_TOTAL=55.33 (USD 15 new over 40.327698).
# Each run gets a hard budget B: its meter cap = min(ledger_now + B, CAP_TOTAL - sum(budgets of runs in flight) - SCORE_RES).
# Before each start: projected ledger + inflight budgets + B + SCORE_RES > CAP_TOTAL -> BLOCK (exit 3).
# Memory rule: 2nd concurrent run only if anon <= 7.5e9 and oom_kill unchanged since queue start; if oom_kill rose -> 1 at a time.
W=${W:?}; Q=$W/s1_seed2; L=$W/s1_oa/spend_ledger.json; CAP_TOTAL=55.33; SCORE_RES=${SCORE_RES:-2.0}
KEY=${KEY:?}; TOPIC="How do migratory birds find their way?"; PY=${PY:?}
mkdir -p $Q/runs $Q/logs $Q/inflight; cd $W/wt-third-seed; export PATH=$W/bin:$PATH TMPDIR=$W/tmp HF_HOME=$W/repo/.venv/hf
log(){ echo "$(date -u +%T) $*" >> $Q/queue.log; }
oomc(){ awk '/oom_kill /{print $2}' /sys/fs/cgroup/memory.events; }
anon(){ awk '/^anon /{print $2}' /sys/fs/cgroup/memory.stat; }
ledger(){ python3 -c "import json;print(json.load(open('$L'))['total_usd'])"; }
infl_budget(){ cat $Q/inflight/* 2>/dev/null | awk '{s+=$1}END{print s+0}'; }
O0=$(oomc); maxpar=2
run_one(){ name=$1; arm=$2; B=$3
  env -u PYTHONPATH $PY -m omega_harness.s1_oa --arm $arm --seed 2 --rounds 200 --topic "$TOPIC" \
     --out $Q/runs/$name --key-file $KEY --ledger $L --cap $4 --reserve 0 > $Q/logs/$name.log 2>&1
  rc=$?; rm -f $Q/inflight/$name; log "END $name rc=$rc ledger=$(ledger)"
  python3 $Q/../wt-third-seed/results/s1_seed2/check_run.py $Q/runs/$name $arm >> $Q/queue.log 2>&1 || log "CHECK FAILED $name"; }
for spec in ${QUEUE:-Dthin_s2:D:4.0 B_s2:B:4.0 P_s2:P:3.5 A_s2:A:3.0}; do
  name=${spec%%:*}; r=${spec#*:}; arm=${r%%:*}; B=${r#*:}
  [ -e $Q/runs/$name ] && { log "$name exists, skip (no re-runs)"; continue; }
  while :; do n=$(ls $Q/inflight | wc -l); o=$(oomc); [ "$o" != "$O0" ] && maxpar=1
    [ $n -eq 0 ] && break
    [ $n -lt $maxpar ] && [ $(anon) -le 7500000000 ] && break; sleep 30; done
  grep -q "CHECK FAILED" $Q/queue.log && { log "STOP: a run failed check; not starting $name"; break; }
  tot=$(ledger); ib=$(infl_budget)
  if python3 -c "import sys;sys.exit(0 if $tot+$ib+$B+$SCORE_RES>$CAP_TOTAL else 1)"; then
     log "BLOCK before $name: ledger $tot + inflight budgets $ib + budget $B + score reserve $SCORE_RES > $CAP_TOTAL"; break; fi
  cap=$(python3 -c "print(round(min($tot+$B,$CAP_TOTAL-$ib-$SCORE_RES),6))")
  echo $B > $Q/inflight/$name; log "START $name arm=$arm ledger=$tot inflight_budgets=$ib cap_arg=$cap anon=$(anon) oom=$(oomc) maxpar=$maxpar"
  run_one $name $arm $B $cap &
  sleep 60
done
wait; log "QUEUE DONE ledger=$(ledger)"
