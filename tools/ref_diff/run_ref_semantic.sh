#!/bin/sh
# Run the paper's within-run and cross-run scripts UNCHANGED on synthetic logs, with the offline stub `openai`.
# Usage: tools/ref_diff/run_ref_semantic.sh PAPER_REPO SYNTH_DIR OUT_DIR [PYTHON]
#   PAPER_REPO: checkout of github.com/TeerryKkkk/semantic-collapse-replication
#   PYTHON: an interpreter with numpy, pandas, matplotlib, scikit-learn (NOT on this repo's own requirements)
set -e
R=$(cd "$(dirname "$0")/../.." && pwd)
P=$1/metrics; S=$2; O=$3; PY=${4:-python3}
export PYTHONPATH=$R/tools/ref_diff/stub:$R MPLBACKEND=Agg OPENAI_API_KEY=offline-stub-no-key
rm -rf "$O"; mkdir -p "$O"
for f in "$S"/*.txt; do
  "$PY" "$P/compute_within_run_semantic_similarity.py" --input-path "$f" --output-dir "$O/within" > "$O/within_$(basename "$f" .txt).log" 2>&1
done
"$PY" "$P/compute_cross_run_semantic_similarity.py" --input-files "$S"/*.txt --output-dir "$O/cross" > "$O/cross.log" 2>&1
echo "paper outputs in $O"
