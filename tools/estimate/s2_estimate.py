"""S2 cost/time estimate (no API calls). usage: python -m tools.estimate.s2_estimate [--dev-root DIR] [--json OUT]
Per-arm USD/run from metered S1 OpenAI ledgers (gpt-4o-mini + text-embedding-3-large, s1_oa.PRICES);
R/D2 (never run paid) from dev rounds 4-6 chat tokens (chat_stats.json) priced at the same list prices,
plus embedding cost of an S1 B run. 45 runs = 5 arms x 9 (seeds x topics) as given by --runs-per-arm."""
import argparse, glob, json, os, statistics as st

PRICES = {"gpt-4o-mini": (0.15, 0.60), "text-embedding-3-large": (0.13, 0.0)}
LEDGERS = ["results/s1_oa/spend_ledger.json", "results/s1_seed2/ledger/spend_ledger_snapshot_20261218.json"]
S1_MAP = {"B": "B", "P": "P", "C": "Dthin"}   # C (LazyC) has no paid S1 run: Dthin (thin D) is the closest metered proxy


def s1_costs(paths=LEDGERS):
    seen, by = set(), {}
    for p in paths:
        for r in json.load(open(p))["runs"]:
            n = r["run"]
            if r.get("hand_booked") or "_s" not in n or (n, r.get("utc")) in seen or not r.get("usd"):
                continue
            seen.add((n, r.get("utc")))
            by.setdefault(n.rsplit("_s", 1)[0], []).append(r)
    return by


def usd(tok):
    return sum(tok.get(m, [0, 0])[0] / 1e6 * PRICES[m][0] + tok.get(m, [0, 0])[1] / 1e6 * PRICES[m][1] for m in PRICES)


def dev_tokens(root):
    out = {"R": [], "D2": []}
    for d in sorted(glob.glob(os.path.join(root, "dev[456]_runs/do3/*_s[01]/chat_stats.json"))):
        name = d.split("/")[-2]; arm = "R" if name.startswith("R_") else "D2"
        c = json.load(open(d)); out[arm].append((c["prompt_tokens"], c["completion_tokens"], d))
    return out


def ds_oa_ratio(s1, ds_glob="results/s1_ds/transcripts/B_s*/chat_stats.json"):
    """Token ratio OpenAI(gpt-4o-mini) / S1-DS(deepseek) for the same arm B, 200 rounds: the dev rounds ran on
    the DS endpoint, so their raw token counts understate a gpt-4o-mini run."""
    ds = [json.load(open(p)) for p in sorted(glob.glob(ds_glob))]
    oa = [r["tokens"]["gpt-4o-mini"] for r in s1["B"]]
    rp = st.mean(t[0] for t in oa) / st.mean(c["prompt_tokens"] for c in ds)
    rc = st.mean(t[1] for t in oa) / st.mean(c["completion_tokens"] for c in ds)
    return rp, rc, len(ds), len(oa)


def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument("--dev-root", default="..")
    ap.add_argument("--runs-per-arm", type=int, default=9); ap.add_argument("--json", default=None)
    a = ap.parse_args(argv)
    s1 = s1_costs(); est = {}
    for arm, src in S1_MAP.items():
        v = [r["usd"] for r in s1.get(src, [])]
        est[arm] = {"basis": f"S1 metered {src} runs", "n": len(v), "usd_mean": st.mean(v), "usd_max": max(v)}
    emb = st.mean(usd({"text-embedding-3-large": r["tokens"]["text-embedding-3-large"]}) for r in s1["B"])
    rp, rc, nds, noa = ds_oa_ratio(s1)
    for arm, rows in dev_tokens(a.dev_root).items():
        raw = [usd({"gpt-4o-mini": [p, c]}) + emb for p, c, _ in rows]
        v = [usd({"gpt-4o-mini": [p * rp, c * rc]}) + emb for p, c, _ in rows]
        est[arm] = {"basis": f"dev r4-6 DS chat tokens x B OA/DS ratio (prompt {rp:.2f}, completion {rc:.2f}; "
                             f"{noa} OA vs {nds} DS B runs) x gpt-4o-mini price + S1 B embed ${emb:.3f}",
                    "n": len(v), "usd_mean": st.mean(v), "usd_max": max(v), "usd_mean_uncalibrated": st.mean(raw)}
    k = a.runs_per_arm
    tot = {"runs": k * len(est), "usd_mean": k * sum(e["usd_mean"] for e in est.values()),
           "usd_max": k * sum(e["usd_max"] for e in est.values())}
    res = {"per_arm": est, "total": tot, "prices_per_1M": PRICES}
    print(json.dumps(res, indent=1))
    if a.json:
        json.dump(res, open(a.json, "w"), indent=1)


if __name__ == "__main__":
    main()
