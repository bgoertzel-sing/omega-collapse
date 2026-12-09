"""EXPLORATORY: table + curve from s1_oa_windows.py output. usage: s1_oa_plot.py IN.json OUT_PREFIX"""
import json, sys
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
d = json.load(open(sys.argv[1])); out = sys.argv[2]
lo, hi = d["thresholds"]["range"]; ms = d["thresholds"]["max_abs_slope"]
rows = ["| run | window end | within (late mean) | slope /100r | in range | slope ok | all-interval mean 1..end (SI-3.7 style) |", "|---|---|---|---|---|---|---|"]
fig, ax = plt.subplots(figsize=(7, 4))
for name, r in d["runs"].items():
    c = r["curve_within_first"]
    ax.plot([10 * (i + 1) for i in range(len(c))], c, marker=".", label=name)
    for end, w in sorted(r["windows"].items(), key=lambda kv: int(kv[0])):
        a, b = w["window"]
        rows.append(f"| {name} | {end} ({a}-{b}) | {w['within_first']:.4f} | {w['slope_per100']:.4f} | {w['range_ok']} | {w['slope_ok']} | {sum(c[:int(end)//10])/(int(end)//10):.4f} |")
ax.axhspan(lo, hi, alpha=.15, color="green", label=f"A0 range {lo}-{hi}")
ax.set_xlabel("round (end of 10-round interval)"); ax.set_ylabel("1 - cos(e_t, e_1)")
ax.set_title("A0 within-run distance (EXPLORATORY)"); ax.legend()
fig.tight_layout(); fig.savefig(out + ".png", dpi=120)
open(out + ".md", "w").write("\n".join(rows) + "\n"); print("\n".join(rows))
