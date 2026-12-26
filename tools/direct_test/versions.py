"""Same code, models and packages on both machines (docs/DIRECT_TEST_PLAN.md section 9).

usage: python -m tools.direct_test.versions --write     once, on vm3, at the reviewed commit
       python -m tools.direct_test.versions             exit 0 if this machine matches, 1 with the differences

results/direct_test/manifest.json is this test's own manifest (tools/manifest: code, wmtm and GoalChainer commits, bge
revision). results/direct_test/versions.json holds the Python version and every package of the run environment.
"""
import argparse
import importlib.metadata
import json
import platform
import re
import sys
from pathlib import Path

from tools.manifest import manifest

DIR = Path(__file__).resolve().parents[2] / "results" / "direct_test"
NOT_USED_IN_RUNS = {"pip", "setuptools", "wheel", "uv"}


def installed():
    pk = {re.sub(r"[-_.]+", "-", d.metadata["Name"]).lower(): d.version for d in importlib.metadata.distributions()}
    return {"python": platform.python_version(),
            "packages": {k: v for k, v in sorted(pk.items()) if k not in NOT_USED_IN_RUNS}}


def flat(d, pre=""):
    out = {}
    for k, v in d.items():
        out.update(flat(v, f"{pre}{k} ") if isinstance(v, dict) else {f"{pre}{k}": v})
    return out


def compare(want, have):
    w, h = flat(want), flat(have)
    return [f"{k}: want {w.get(k)}, have {h.get(k)}" for k in sorted(set(w) | set(h)) if w.get(k) != h.get(k)]


def differences(where=DIR):
    try:
        man = json.loads((where / "manifest.json").read_text())
        ver = json.loads((where / "versions.json").read_text())
    except OSError as e:
        return [f"missing {e.filename}"]
    now = manifest.build()
    empty = [k for k, v in flat(now["frozen"]).items() if v is None]
    return [f"not found: {k}" for k in empty] + compare(man["frozen"], now["frozen"]) + compare(ver, installed())


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args(argv)
    if a.write:
        DIR.mkdir(parents=True, exist_ok=True)
        for name, d in (("manifest.json", manifest.build()), ("versions.json", installed())):
            (DIR / name).write_text(json.dumps(d, indent=1, sort_keys=True) + "\n")
    bad = differences()
    print("\n".join(bad) or "match")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
