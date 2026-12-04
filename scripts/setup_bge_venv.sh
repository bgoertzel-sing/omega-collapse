#!/bin/sh
# One-line setup of the project venv with the local bge-small embedder (no system changes):
#   sh scripts/setup_bge_venv.sh
# Creates ./.venv, installs CPU-only torch + requirements-bge.txt, and caches the pinned model
# (BAAI/bge-small-en-v1.5 at WMTM's PINNED_REVISION) into ./.venv/hf. Use it with:
#   . .venv/bin/activate && export HF_HOME=$PWD/.venv/hf
#   python -m omega_collapse.memgoal.smoke --arm C --rounds 10 --bge --out runs/smoke-C-bge
set -eu
unset PYTHONPATH   # a PYTHONPATH with other packages (e.g. an old huggingface_hub) would leak into the venv
cd "$(dirname "$0")/.."
PY=${PYTHON:-python3}
WMTM=${WMTM_PATH:-$(cd .. && pwd)/deps/wmtm}
[ -d .venv ] || "$PY" -m venv .venv
# torch's CPU wheel is ~210 MB: download through the venv, not /tmp (a small tmpfs truncates it at ~150 MB)
mkdir -p .venv/tmp && export TMPDIR="$PWD/.venv/tmp"
.venv/bin/pip install -q --upgrade pip
.venv/bin/pip install -q torch --index-url https://download.pytorch.org/whl/cpu
.venv/bin/pip install -q -r requirements-bge.txt
HF_HOME="$PWD/.venv/hf" .venv/bin/python "$WMTM/scripts/cache_embed_model.py"
echo "bge venv ready: . .venv/bin/activate && export HF_HOME=$PWD/.venv/hf"
