# Pinned dependencies
| dep | repo | commit | how |
|---|---|---|---|
| WMTM | github.com/bgoertzel-sing/wmtm | 8bfbef9a9771656d21e4eb87347ab376ff534a68 (main, PR #122; runs before the direct test used 007ca489991dc2ef4f18c72dd803383178a177cb) | checkout at `$WMTM_PATH` (default `../deps/wmtm`); `wmtm_memory.wmtm_commit()` reads it and every run records it; `pin_check()` refuses a different commit unless `OMEGA_ALLOW_WMTM_DRIFT=1` |
