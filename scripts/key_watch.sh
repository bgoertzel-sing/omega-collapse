# 22:26 waits for the OpenAI key; then 2-round A0 canary through the exact production path (s1_oa, same ledger);
# only if canary gate.json is clean -> enqueue the A0 gate (A0_0 A0_1). Never prints the key.
W=/hive/protomega/work/omega-collapse; KEY=/hive/protomega/secrets/openai_key; O=$W/pilot_oa; LOG=$W/pilot_queue.log
cd $W/repo; export PATH=$W/bin:$PATH HF_HOME=$PWD/.venv/hf TMPDIR=/tmp
while [ ! -r $KEY ]; do sleep 60; done
echo "$(date -u +%H:%M:%S) key present -> OA canary A0 2 rounds" >> $LOG
env -u PYTHONPATH timeout 900 .venv/bin/python -m omega_harness.s1_oa --arm A0 --seed 99 --rounds 2 --out $O/canary_A0 --key-file $KEY --ledger $O/spend_ledger.json --cap 40 --reserve 2 > $O/canary_A0.log 2>&1
rc=$?
if [ $rc = 0 ] && grep -q '"zero_embeddings": 0' $O/canary_A0/gate.json && grep -q '"status": "ok"' $O/canary_A0/gate.json; then
  echo "A0_0 A0_1" > $W/oa_queue.txt; echo "$(date -u +%H:%M:%S) OA canary PASS ($(tail -1 $O/canary_A0.log | cut -c1-150)) -> queued A0_0 A0_1" >> $LOG
else
  echo "$(date -u +%H:%M:%S) OA canary FAIL rc=$rc ($(tail -1 $O/canary_A0.log | cut -c1-200)) -> nothing queued" >> $LOG
fi
