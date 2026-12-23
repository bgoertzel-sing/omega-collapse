"""Markdown tables for docs/MEMGEN_SEALED_SIZE.md from the output of sealed_size.py (no new computation).

    python3 tools/memgen/sealed_size_tables.py results/memgen/sealed_size/sizes.json > results/memgen/sealed_size/tables.md
"""
import json
import sys

P_SHOW = (0.40, 0.45, 0.50, 0.55, 0.60, 0.70)


def get(rows, n, k, m, p):
    for r in rows:
        if (r["agents"], r["runs"], r["pairs_per_run"], r["p_true"]) == (n, k, m, p):
            return r
    raise KeyError((n, k, m, p))


def f(x):
    return "%.3f" % x


def main(path):
    d = json.load(open(path))
    print("seed %d, %d simulated tests per cell, numpy %s\n" % (d["seed"], d["reps"], d["numpy"]))
    print("## T0. Correlation scenarios for (b) (ASSUMED)\n")
    print("| scenario | SD run / pair / agent (logit) | latent share common to a run | common to a pair |")
    print("|---|---|---|---|")
    for s, v in d["b"].items():
        print("| %s | %s | %s | %s |" % (s, " / ".join(str(x) for x in v["sds_logit_run_pair_agent"]),
                                        v["latent_icc"]["same_run"], v["latent_icc"]["same_pair"]))
    for scen in ("independent", "moderate", "strong", "extreme"):
        rows = d["b"][scen]["rows"]
        print("\n## T1-%s. P(one group passes (b)), 8 pairs per run, by true used rate\n" % scen)
        print("| agents | runs | callbacks | " + " | ".join("p=%.2f" % p for p in P_SHOW) + " |")
        print("|---|---|---|" + "---|" * len(P_SHOW))
        for n in (2, 3, 5):
            for k in (2, 3, 4, 6, 8):
                r0 = get(rows, n, k, 8, 0.5)
                print("| %d | %d | %d | " % (n, k, r0["callbacks"])
                      + " | ".join(f(get(rows, n, k, 8, p)["p_group_pass"]) for p in P_SHOW) + " |")
    print("\n## T2. Pairs per run against runs: P(one group passes (b)) at p=0.40 / p=0.60\n")
    print("| scenario | agents | runs | " + " | ".join("%d pairs" % m for m in (4, 8, 12, 16)) + " |")
    print("|---|---|---|---|---|---|---|")
    for scen in ("moderate", "strong", "extreme"):
        rows = d["b"][scen]["rows"]
        for n in (2, 5):
            for k in (2, 4, 6, 8):
                cells = []
                for m in (4, 8, 12, 16):
                    lo, hi = get(rows, n, k, m, 0.40)["p_group_pass"], get(rows, n, k, m, 0.60)["p_group_pass"]
                    cells.append("%s / %s" % (f(lo), f(hi)))
                print("| %s | %d | %d | %s |" % (scen, n, k, " | ".join(cells)))
    print("\n## T3. Whole test on (b), all six groups\n")
    print("| scenario | runs | pairs | all at 0.45 | all at 0.55 | all at 0.60 | all at 0.70 | one at 0.40, rest 0.70 | one at 0.45, rest 0.70 |")
    print("|---|---|---|---|---|---|---|---|---|")
    for scen in ("independent", "moderate", "strong", "extreme"):
        for r in d["b_whole_test"][scen]:
            if r["pairs_per_run"] not in (8, 12):
                continue
            a, o = r["all_groups_at_p"], r["one_group_low_others_0.70"]
            print("| %s | %d | %d | %s | %s | %s | %s | %s | %s |" % (
                scen, r["runs"], r["pairs_per_run"], f(a["0.45"]), f(a["0.55"]), f(a["0.6"]), f(a["0.7"]),
                f(o["0.4"]), f(o["0.45"])))
    print("\n## T4. Mark (a): P(whole test passes (a)), every agent of every run >= 0.90 (ASSUMED spreads)\n")
    mus = [r["true_mean_recency"] for r in d["a"]["small"]["rows"] if r["runs"] == 2]
    print("| spread (SD run, agent) | runs | " + " | ".join("mean %.2f" % m for m in mus) + " |")
    print("|---|---|" + "---|" * len(mus))
    for s, v in d["a"].items():
        for k in (2, 3, 4, 6, 8):
            rr = [r for r in v["rows"] if r["runs"] == k]
            print("| %s %s | %d | %s |" % (s, tuple(v["sd_run_agent"]), k,
                                         " | ".join(f(r["p_test_pass_all_six"]) for r in rr)))
    print("\n## T5. Length: rounds needed for the 80-record gap, and what a run length leaves\n")
    L = d["length"]
    print(L["assumption"] + "\n")
    print("| agents | records/round worst / dev6 low / high | rounds for 80 records worst / low / high | rounds | last callback round | fact rounds available | max pairs, facts 5 rounds apart | (a) reads per agent | heard at end |")
    print("|---|---|---|---|---|---|---|---|---|")
    for n, g in L["groups"].items():
        rpr, gap = g["records_per_round"], g["rounds_for_80_records"]
        for rounds, b in g["by_run_length"].items():
            print("| %s | %s / %s / %s | %s / %s / %s | %s | %s | %s | %s | %s | %s-%s |" % (
                n, rpr["worst"], rpr["dev6_low"], rpr["dev6_high"], gap["worst"], gap["dev6_low"], gap["dev6_high"],
                rounds, b["last_callback_round"], b["fact_rounds_available"], b["max_pairs_facts_5_rounds_apart"],
                b["a_reads_per_agent_dev6_low"], *b["heard_at_end_dev6_low_high"]))
    print("\n## T5b. Pilot (MEASURED, 20 rounds) against the ranges used for sizing\n")
    P = d["pilot"]
    print("Source: %s. dev6 per agent per round: records %s-%s, calls %s-%s; pooled %s s per call.\n" % (
        P["source"], *P["dev6_records_per_agent_round"], *P["dev6_calls_per_agent_round"], P["pooled_seconds_per_call"]))
    print("| agents | rounds | records | calls | seconds | records/round | records/agent/round | calls/agent/round | s/call | rounds for 80 records | inside dev6 records / calls / 3-10 s |")
    print("|---|---|---|---|---|---|---|---|---|---|---|")
    for n, g in P["groups"].items():
        print("| %s | %d | %d | %d | %d | %s | %s | %s | %s | %s | %s / %s / %s |" % (
            n, g["rounds"], g["records"], g["calls"], g["seconds"], g["records_per_round"],
            g["records_per_agent_round"], g["calls_per_agent_round"], g["seconds_per_call"],
            L["groups"][n]["pilot_measured_20_rounds"]["rounds_for_80_records"],
            g["inside_dev6_records_range"], g["inside_dev6_calls_range"], g["inside_3_10_s"]))
    print("\n## T6. Cost of the sealed set, 200 rounds (calls MEASURED per 3-agent run; scaling ASSUMED, checked by the pilot; s/call MEASURED by the pilot)\n")
    print("| runs per group | runs | 3-agent-run equivalents | calls | sequential hours at measured %s s/call | sequential hours at the earlier 3-10 s bracket | replay core-hours off / on |" % P["pooled_seconds_per_call"])
    print("|---|---|---|---|---|---|---|")
    for c in d["cost"]:
        rp = c["replay_core_hours_per_memory_version"]
        print("| %d | %d | %s | %d-%d | %s-%s | %s-%s | %s-%s / %s-%s |" % (
            c["runs_per_group"], c["runs"], c["three_agent_200_round_equivalents"], c["calls"][0], c["calls"][1],
            *c["sequential_hours_at_measured_pilot_s_per_call"],
            *c["sequential_hours_at_assumed_3_to_10_s_per_call"], *rp["off"], *rp["on"]))


if __name__ == "__main__":
    main(sys.argv[1])
