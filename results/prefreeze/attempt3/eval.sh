#!/bin/sh
# Pre-freeze ONE metric look. Run only after B_s0,P_s0,B_s1,P_s1 are finished and copied into ../pf_eval.
# Judge: DS v4-flash on the hive endpoint (no OpenAI). Embedder: UAE-Large-V1 via the hive endpoint, cache ../pf_cache.
set -e
cd /home/omegarunner/work/oc-pf
PY="env -u PYTHONPATH HF_HOME=/home/omegarunner/work/oc-sensor/.venv/hf HF_HUB_OFFLINE=1 PYTHONPATH=. ../oc-sensor/.venv/bin/python"
E=/home/omegarunner/work/pf_eval; OUT=/home/omegarunner/work/pf_out; mkdir -p $OUT
$PY -m omega_collapse.eval.judge_runs --runs-dir $E --base-url "$EMBEDDING_BASE_URL" --key-env EMBEDDING_API_KEY --skip-unusable > $OUT/judge_full.json 2> $OUT/judge_full.err
echo "judge_runs rc=$?"
$PY -m omega_harness.s2_eval --results $E --cache-dir /home/omegarunner/work/pf_cache --judge-dir $E \
  --margin-file results/prefreeze/m_order.json --cross-check-model WhereIsAI/UAE-Large-V1 --dim 1024 \
  --base-url "$EMBEDDING_BASE_URL" --key-env EMBEDDING_API_KEY \
  --judge-equal-model deepseek/deepseek-v4-flash-0731 --judge-base-url "$EMBEDDING_BASE_URL" --judge-key-env EMBEDDING_API_KEY \
  --write-equalized $OUT/equalized --out $OUT/s2_eval > $OUT/s2_eval.stdout 2> $OUT/s2_eval.err
echo "s2_eval rc=$?"
