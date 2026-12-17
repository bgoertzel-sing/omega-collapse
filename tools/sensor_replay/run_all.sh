#!/bin/sh
# Offline D2 sensor calibration on the six s1_ds A/B transcripts ($0: local bge, no LLM, no network).
#   sh tools/sensor_replay/run_all.sh CACHE_DIR
# Needs the bge venv (sh scripts/setup_bge_venv.sh). Writes results/sensor_calib/{thresholds.json,report.json,SHA256SUMS}.
set -e
CACHE=${1:?cache dir}
export PYTHONPATH="$PWD" HF_HOME="${HF_HOME:-$PWD/.venv/hf}"
.venv/bin/python -m tools.sensor_replay.embed_cache "$CACHE"
.venv/bin/python -m tools.sensor_replay.calibrate "$CACHE" results/sensor_calib
(cd results/sensor_calib && sha256sum thresholds.json report.json > SHA256SUMS && cat SHA256SUMS)
