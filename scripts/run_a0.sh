#!/bin/sh
# A0 gate: unchanged scaffold, 3 seeds x 200 rounds, gpt-4o-mini. Compare with SI 2.7 / ED1.
# usage: OPENAI_API_KEY=... sh scripts/run_a0.sh     or     sh scripts/run_a0.sh --key-file PATH
# Extra args (e.g. --agent-models, --referee-model, --embedder) are passed to each run.
set -eu
cd "$(dirname "$0")/.."
PY=${PY:-../venv/bin/python}
export TMPDIR=${TMPDIR:-/tmp}
if [ -z "${OPENAI_API_KEY:-}" ] && ! printf '%s ' "$@" | grep -q -- --key-file; then
  echo "run_a0: no OPENAI_API_KEY and no --key-file; refusing to start" >&2; exit 2
fi
for s in 1 2 3; do
  env -u PYTHONPATH "$PY" -m omega_harness.run --arm A0 --seed "$s" --rounds 200 --out "runs/a0_s$s" "$@"
  test -s "runs/a0_s$s/transcript.txt" || { echo "run_a0: seed $s produced no transcript" >&2; exit 3; }
done
for s in 1 2 3; do
  env -u PYTHONPATH "$PY" vendor/semantic-collapse-replication/metrics/compute_within_run_semantic_similarity.py \
    --input-path "runs/a0_s$s/transcript.txt" --output-dir "runs/a0_s$s/metrics"
done
echo "A0 done: compare runs/a0_s*/metrics/*.csv with SI 2.7 / ED1"
