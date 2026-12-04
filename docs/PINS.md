# Pinned dependencies
| dep | repo | commit | how |
|---|---|---|---|
| WMTM | github.com/bgoertzel-sing/wmtm | 007ca489991dc2ef4f18c72dd803383178a177cb (main, 2026-12-02, PR #81) | checkout at `$WMTM_PATH` (default `../deps/wmtm`); `wmtm_memory.wmtm_commit()` reads it and every run records it; `pin_check()` refuses a different commit unless `OMEGA_ALLOW_WMTM_DRIFT=1` |
