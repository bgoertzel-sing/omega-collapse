"""Metered scoring for S1-OpenAI: runs omega_collapse.eval.pipeline with its text-embedding-3-large
client wrapped by the s1_oa Meter, so scoring embeds go to the same spend ledger and the same cap.

usage: python -m omega_harness.s1_oa_score --key-file F --ledger L --run-id ID [--cap 40] [--reserve 2] -- <pipeline args>
The key is read into the environment only; never printed or written. Cache hits cost nothing and are not metered.
"""
import argparse, os, sys

from .s1_oa import Meter


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    rest = argv[argv.index("--") + 1:] if "--" in argv else []
    own = argv[:argv.index("--")] if "--" in argv else argv
    ap = argparse.ArgumentParser()
    ap.add_argument("--key-file", required=True); ap.add_argument("--ledger", required=True)
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--cap", type=float, default=40.0); ap.add_argument("--reserve", type=float, default=2.0)
    a = ap.parse_args(own)
    with open(a.key_file) as f:
        os.environ["OPENAI_API_KEY"] = f.read().strip()
    meter = Meter(os.path.abspath(a.ledger), a.cap, a.reserve)
    meter.check()
    import openai
    _Orig = openai.OpenAI

    def metered_openai(*args, **kw):
        c = _Orig(*args, **kw)
        meter.wrap(c.embeddings, "embed")
        return c
    openai.OpenAI = metered_openai
    from omega_collapse.eval import pipeline
    rc = 1
    try:
        rc = pipeline.main(rest)
    finally:
        total = meter.commit(a.run_id)
        print(f'{{"score_run": "{a.run_id}", "score_usd": {round(meter.usd, 6)}, "total_usd": {total}}}')
    return rc


if __name__ == "__main__":
    sys.exit(main())
