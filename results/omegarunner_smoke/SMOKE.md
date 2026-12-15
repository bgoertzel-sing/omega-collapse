# OmegaRunner smoke test (vm3)

Commit tested: 666d024858c41c83361856d46237eb6a5006d428

## Host
```
$ nproc
4
$ free -g
               total        used        free      shared  buff/cache   available
Mem:              15           1           6           0           8          13
Swap:              0           0           0
$ df -h $HOME
Filesystem      Size  Used Avail Use% Mounted on
/dev/sda1       159G  8.2G  151G   6% /
```

## Python
- Python version: Python 3.10.12
- pip freeze sha256: e0fa8d1454bd6454f852df4fa1f59a4f9d8d7fa9de6571cd508f96953585d7cd

## Tests
- Test command: `env -u PYTHONPATH TMPDIR=/tmp venv/bin/python -m pytest -q --basetemp=/dev/shm/oc_bt tests/`
- Runner output: `171 passed, 1 skipped, 63 warnings in 12.56s`
- Counts: passed 171, skipped 1, failed 0, xfailed 0

## Total time
- 181 s (venv build 168 s + test run 13 s)
