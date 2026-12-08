#!/bin/sh
# A0 gate: unchanged scaffold, 3 seeds x 200 rounds, gpt-4o-mini. Compare with SI 2.7 / ED1.
# usage: OPENAI_API_KEY=... sh scripts/run_a0.sh     or     sh scripts/run_a0.sh --key-file PATH
#        PY=/path/to/python sh scripts/run_a0.sh ...  (default .venv/bin/python, the repo venv)
# Extra args (e.g. --agent-models, --referee-model, --embedder) are passed to each run.
set -eu
cd "$(dirname "$0")/.."
# Interpreter: the documented repo venv .venv (sh scripts/setup_bge_venv.sh, then
# .venv/bin/pip install -r requirements.txt), or any other via PY=/path/to/python.
PY=${PY:-.venv/bin/python}
[ -x "$PY" ] || { echo "run_a0: no interpreter at $PY; run sh scripts/setup_bge_venv.sh (+ pip install -r requirements.txt) or set PY=/path/to/python" >&2; exit 2; }
export TMPDIR=${TMPDIR:-/tmp}
# --key-file PATH is consumed here and exported, so the vendored metric step (which only reads
# the environment) gets the key too. The key is never echoed or written anywhere.
ARGS=""
while [ $# -gt 0 ]; do
  case "$1" in
    --key-file) [ -r "${2:-}" ] || { echo "run_a0: --key-file needs a readable path" >&2; exit 2; }
                OPENAI_API_KEY=$(tr -d '[:space:]' < "$2"); export OPENAI_API_KEY; shift 2 ;;
    *) ARGS="$ARGS $(printf '%s' "$1" | sed "s/'/'\\\\''/g; s/^/'/; s/$/'/")"; shift ;;
  esac
done
eval "set -- $ARGS"
if [ -z "${OPENAI_API_KEY:-}" ]; then
  echo "run_a0: no OPENAI_API_KEY and no --key-file; refusing to start" >&2; exit 2
fi
"$PY" -c "import pandas, matplotlib, sklearn" 2>/dev/null || { echo "run_a0: metric deps missing; pip install -r requirements.txt" >&2; exit 2; }
for s in 1 2 3; do
  env -u PYTHONPATH "$PY" -m omega_harness.run --arm A0 --seed "$s" --rounds 200 --out "runs/a0_s$s" "$@"
  test -s "runs/a0_s$s/transcript.txt" || { echo "run_a0: seed $s produced no transcript" >&2; exit 3; }
done
for s in 1 2 3; do
  env -u PYTHONPATH "$PY" vendor/semantic-collapse-replication/metrics/compute_within_run_semantic_similarity.py \
    --input-path "runs/a0_s$s/transcript.txt" --output-dir "runs/a0_s$s/metrics"
done
echo "A0 done: compare runs/a0_s*/metrics/*.csv with SI 2.7 / ED1"
