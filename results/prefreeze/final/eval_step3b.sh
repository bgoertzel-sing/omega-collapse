#!/bin/sh
# answer 4 (cos 15:54): step 3 ONLY, once, after copying 4 gate.json pf_runs->pf_eval unchanged. Same code/settings/inputs/judge files as eval_final.sh lines 12-15; no judge calls. New OUT dir.
cd /home/omegarunner/work/oc-pf
PY="env -u PYTHONPATH HF_HOME=/home/omegarunner/work/oc-sensor/.venv/hf HF_HUB_OFFLINE=1 PYTHONPATH=. ../oc-sensor/.venv/bin/python"
E=/home/omegarunner/work/pf_eval; Q=/home/omegarunner/work/pf_out/equalized; OUT=/home/omegarunner/work/pf_out/final_step3b
mkdir -p $OUT
date -u +%FT%TZ > $OUT/step3.started
$PY -m omega_harness.s2_eval --results $E --cache-dir /home/omegarunner/work/pf_cache --judge-dir $E \
  --margin-file results/prefreeze/m_order.json --cross-check-model WhereIsAI/UAE-Large-V1 --dim 1024 \
  --base-url "$EMBEDDING_BASE_URL" --key-env EMBEDDING_API_KEY \
  --judge-equal-dir $Q --out $OUT/s2_eval > $OUT/s2_eval.stdout 2> $OUT/s2_eval.err
echo "s2_eval rc=$?" > $OUT/step3.rc
