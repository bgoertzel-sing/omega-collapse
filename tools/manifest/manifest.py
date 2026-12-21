"""S2 freeze manifest (t-2026-12-20-omega-collapse-s2-readiness).

Hashes everything that decides what a run does: the harness (omega_harness/*.py: drive, drive_hook, gc_runner,
config, arms, drivers), the controller package (omega_collapse/memgoal/*.py: controller, drive_controller, sensors,
scores, embed), the sensor thresholds file, the D2/R GoalChainer domain (.metta), the arm prompts, the vendored
simulation package, plus the WMTM commit, the GoalChainer runtime versions and
the embedder pin. manifest_sha = sha256 of the canonical JSON of the "frozen" part only, so a changed covered file
or dependency changes it, and a docs/results-only commit does not.
usage: python -m tools.manifest.manifest [--out results/s2_ready/manifest.json] [--check FILE]
  --check FILE: exit 2 if the current tree's manifest_sha differs from FILE's (launcher uses this).
"""
import argparse, glob, hashlib, json, os, subprocess, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
COVERED = ("omega_harness/*.py", "omega_harness/**/*.py", "omega_collapse/memgoal/*.py", "omega_collapse/memgoal/**/*.py",
           # run-time data and vendored code the S2 arms load (review 1, finding 1):
           "results/sensor_calib/thresholds.json",          # D2/R sensor thresholds (drive_hook.THRESHOLDS_PATH)
           "omega_collapse/memgoal/gc_domain/*.metta",      # GoalChainer domain of D2/R (drive.DOMAIN_PATH)
           "omega_harness/prompts/*.txt",                   # arm prompt suffixes (config.py)
           "vendor/semantic-collapse-replication/simulation/*.py")   # imported by run.py, patch.py, s1_oa.py
EMBEDDER = {"model": "BAAI/bge-small-en-v1.5"}


def _sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        h.update(f.read())
    return h.hexdigest()


def covered_files(root=ROOT):
    fs = set()
    for g in COVERED:
        fs.update(os.path.relpath(p, root) for p in glob.glob(os.path.join(root, g), recursive=True))
    return sorted(f for f in fs if "__pycache__" not in f)


def _git(path, *a):
    try:
        return subprocess.run(["git", "-C", path, *a], capture_output=True, text=True, check=True).stdout.strip()
    except Exception:   # noqa: BLE001
        return None


def wmtm_version():
    p = os.environ.get("WMTM_PATH")
    return {"commit": _git(p, "rev-parse", "HEAD") if p else None}


def gc_version():
    py = os.environ.get("GC_V2_PYTHON")
    if not py:
        return {"python": None}
    code = ("import importlib.metadata as m, json; print(json.dumps({d: m.version(d) for d in "
            "('pymetta','omegaclaw-goalchainer')}))")
    try:
        v = json.loads(subprocess.run([py, "-c", code], capture_output=True, text=True, check=True).stdout)
    except Exception:   # noqa: BLE001
        v = {}
    src = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(py))))   # <rt>/src/.venv/bin/python -> <rt>/src
    v["src_commit"] = _git(src, "rev-parse", "HEAD")
    return v


def embedder():
    sys.path.insert(0, ROOT)
    from omega_collapse.memgoal.embed import BgeEmbedder as E   # noqa: E402  (pin lives in embed.py)
    return dict(EMBEDDER, revision=E.REVISION)


def build(root=ROOT, deps=True):
    frozen = {"files": {f: _sha(os.path.join(root, f)) for f in covered_files(root)}}
    if deps:
        frozen.update(wmtm=wmtm_version(), goalchainer=gc_version(), embedder=embedder())
    sha = hashlib.sha256(json.dumps(frozen, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return {"manifest_sha": sha, "start_commit": _git(root, "rev-parse", "HEAD"), "frozen": frozen}


def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument("--out"); ap.add_argument("--check")
    a = ap.parse_args(argv)
    m = build()
    if a.check:
        want = json.load(open(a.check))["manifest_sha"]
        if want != m["manifest_sha"]:
            print(f"MANIFEST MISMATCH: tree {m['manifest_sha']} != {a.check} {want}"); return 2
        print(f"manifest ok {want}"); return 0
    if a.out:
        # Review 1, finding 2: say plainly which commit the manifest was taken at (the branch head when built,
        # not the task base) and what it is valid for.
        m["built_at_commit"] = m["start_commit"]
        m["scope"] = ("taken at built_at_commit (the head when built); valid for any commit whose covered files "
                      "and pinned deps hash to manifest_sha; the launcher checks this before every batch")
        os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
        json.dump(m, open(a.out, "w"), indent=1, sort_keys=True)
    print(m["manifest_sha"]); return 0


if __name__ == "__main__":
    sys.exit(main())
