import json, sys
d = json.load(open(sys.argv[1]))
print("| run | records | flag | scored | valid (budget and cap) | budget_trips | recency min | over-cap reads | max items | max resident | callbacks | recalled | used_rate | held (diag.) |")
print("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
for k in sorted(d):
    v = d[k]
    run, flag = k.split(".")[0], k.split(".")[1]
    for s in ("memory", "window"):
        m = v[s]
        who = "WMTM 65cb77a" if s == "memory" else "last-60 window"
        print(f"| {run} | {v['n_records']} | {flag} | {who} | {m['valid']} | {v['budget_trips']} | "
              f"{m['recency_min']} | {m['over_cap_reads']} | {m['max_items']} | {m['max_resident']} | {m['callbacks']} | "
              f"{m['recalled_rate']} | "
              f"{m['used_rate']} | {m['held_rate_diagnostic']} |")
