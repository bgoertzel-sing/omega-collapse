"""Diff our port (omega_collapse.metrics.semantic) against the paper's scripts run unchanged (tools/ref_diff/run_ref.sh).

Both sides get identical raw embeddings (fake_embed via the stub openai package). Compares the CSV TEXT the paper
writes with the CSV text our port writes, byte for byte, and prints a unified diff of any difference.
Usage: python tools/ref_diff/compare_semantic.py SYNTH_DIR REF_DIR
"""
import difflib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from omega_collapse.metrics import semantic as S  # noqa: E402
from omega_collapse.metrics.fake_embed import FakeEmbeddingsClient  # noqa: E402


def same(label, ours, ref_path):
    ref = Path(ref_path).read_text()
    if ours == ref:
        print(f"IDENTICAL {label}: {len(ref)} bytes, {ref.count(chr(10))} lines ({Path(ref_path).name})")
        return True
    print(f"DIFFERENT {label}:")
    sys.stdout.writelines(list(difflib.unified_diff(ref.splitlines(True), ours.splitlines(True), "paper", "port"))[:40])
    return False


def main(synth, ref):
    synth, ref = Path(synth), Path(ref)
    files = sorted(synth.glob("*.txt"))
    ok = True
    for f in files:
        w = S.within_run(f.read_text(encoding="utf-8", errors="ignore"), FakeEmbeddingsClient(), f.stem)
        tag = f"{f.stem}__%s_embedding_openai_w10_hop10.csv"
        ok &= same(f"within {f.stem} table", S.to_csv_text(w["rows"]), ref / "within" / (tag % "win_centroid"))
        ok &= same(f"within {f.stem} summary", S.to_csv_text([w["summary"]]), ref / "within" / (tag % "summary"))
    x = S.cross_run({f.name: f.read_text(encoding="utf-8", errors="ignore") for f in files}, FakeEmbeddingsClient())
    ok &= same("cross pairwise_curves", S.to_csv_text(x["pairwise"]), ref / "cross" / "pairwise_curves.csv")
    ok &= same("cross weighted_mean", S.to_csv_text(x["weighted_mean"]), ref / "cross" / "weighted_mean_auxiliary.csv")
    ok &= same("cross vocab_growth", S.to_csv_text(x["growth"]), ref / "cross" / "perfile_vocab_growth.csv")
    print("ALL IDENTICAL" if ok else "MISMATCH")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
