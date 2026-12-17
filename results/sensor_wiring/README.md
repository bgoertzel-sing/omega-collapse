# Sensor wiring runs (t-2026-12-17-omega-collapse-sensor-wiring)

Code: branch hive/t-2026-12-17-omega-collapse-sensor-wiring, base origin/main cb1ad59 (includes the health-logging merge).
Every run here uses NeedSensors with the calibrated params of results/sensor_calib/thresholds.json
(sha256 e0d09d8f13bcaa8f4e3db2fe4b96953e28ada9a945ce650723bd504b73749aa5). Both mocks use hash embeddings
(HashEmbedder); flags.json / omega_run.json `sensor_embedder` record this and give the calibration embedder
(BAAI/bge-small-en-v1.5 at 5c38ec7c405ec4b44b94cc5a9bb96e735b38267a) next to it. $0, no LLM, no network.

| Path | What |
|---|---|
| d2_mock_200_seed7/ | D2 mock, 200 rounds, seed 7, v2_native core through gc_runner: `PYTHONPATH=. WMTM_PATH=<wmtm> python -m tools.health.mock_d2 run --rounds 200 --seed 7 --out results/sensor_wiring/d2_mock_200_seed7` (v2 sqlite stores deleted afterwards) |
| r_mock_200_seed7/ | Arm R mock, 200 rounds, seed 7, v2_native core, dthin.LazyR with its default (calibrated) sensors: `PYTHONPATH=. python tools/s2_eval/arm_r_mock.py --out results/sensor_wiring/r_mock_200_seed7 --rounds 200 --seed 7 --core v2_native` (chroma db, WMTM stores and v2 stores deleted afterwards) |
| b_replay/ , b_replay.out | Arm-B sensor replay (tools.health.replay_b) over results/s1_ds/transcripts/B_s0..B_s2, re-run here; identical to results/health_logging/b_replay |
| health_table_d2.out / .json | `python -m tools.health.table results/sensor_wiring/d2_mock_200_seed7 --b results/sensor_wiring/b_replay/B_s0 B_s1 B_s2 --json ...` |
| health_table_r.out / .json | the same for results/sensor_wiring/r_mock_200_seed7/run |
| tests_full_suite.out | full test suite on the final commit |
| SHA256SUMS | checksums of the files above |
