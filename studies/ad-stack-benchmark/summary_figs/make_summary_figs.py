#!/usr/bin/env python3
"""Summary figures for ad-stack-benchmark (reading + plotting only; numbers transcribed from the task tables).

percall_ablation: per-call CPU-s relative to F and peak RSS, from 261217-percall-timings/table_seq.md
  (column 'CPU-s / F'; sequential runs on cores 0-127; F repeats give the +-10 % band).
phases_cpu_recipe: full cold fit CPU-s by phase, E0 / E1 from 261218-timed-fits/timing_table.md, the recipe's
  minimisation = R150 of 261219-recipe-retime/timing_table.md (HARD RULE), its setup + post-fit = E1's (same build).
"""
import os
import wums.plot_tools  # noqa: F401  (style at import, see plotting_and_labels.md)
from wums import plot_tools
import matplotlib.pyplot as plt
import numpy as np

OUT = os.path.dirname(os.path.abspath(__file__))
C = ["#5790fc", "#f89c20", "#e42536", "#964a8b", "#9c9ca1", "#7a21dd"]

# ---------------- per-call ablation ----------------
variants = ["F\n(baseline)", "H\n(!50)", "M\n(!49)", "P\n(!46)", "MPH\n(all three)"]
ratio = {  # CPU-s / F, table_seq.md
    "value + gradient": [1.000, 0.972, 0.937, 0.233, 0.258],
    "HVP": [1.000, 0.962, 0.887, 0.258, 0.238],
    "dense Hessian": [1.000, 1.027, 0.940, 0.268, 0.249],
}
rss = [192.4, 192.8, 56.1, 191.6, 58.6]  # GB, hvp_next rows
fig, (a1, a2) = plt.subplots(
    1, 2, figsize=(14, 5.2), gridspec_kw=dict(width_ratios=[1.6, 1])
)
x = np.arange(len(variants))
w = 0.26
a1.axhspan(0.9, 1.1, color="0.88", zorder=0, label="F repeat scatter ($\\pm$10 %)")
for k, (lab, v) in enumerate(ratio.items()):
    a1.bar(
        x + (k - 1) * w, v, w, color=C[k], label=lab, edgecolor="k", lw=0.4, zorder=2
    )
a1.set_xticks(x)
a1.set_xticklabels(variants, fontsize=14)
a1.set_ylabel("CPU-s per call / F")
a1.set_ylim(0, 1.45)
a1.legend(fontsize=12, ncol=2, loc="upper right")
a1.text(
    0.02,
    0.97,
    "F: value+grad ~1.6k, HVP ~3.2k,\ndense Hessian 182k CPU-s",
    transform=a1.transAxes,
    va="top",
    fontsize=11,
)
a2.bar(x, rss, 0.6, color=C[4], edgecolor="k", lw=0.4)
for xi, r in zip(x, rss):
    a2.text(xi, r + 4, f"{r:.0f}", ha="center", fontsize=12)
a2.set_xticks(x)
a2.set_xticklabels(variants, fontsize=12)
a2.set_ylabel("peak RSS [GB]")
a2.set_ylim(0, 230)
fig.tight_layout()
plot_tools.save_pdf_and_png(OUT, "percall_ablation", fig)
plt.close(fig)

# ---------------- phases ----------------
phases = ["setup", "minimisation", "post-fit Hessian", "impacts", "hists + EDM"]
cpu = {
    "E0: F, exact cold": [14704, 6355226, 226099, 215021 + 69, 244885 + 75],
    "E1: MPH+!43, exact cold": [3102, 1756897, 47070, 309 + 122, 1128 + 59],
    "R150: MPH+!43, GN 150 it\n$\\rightarrow$ precond. exact\n(post-fit = E1's)": [
        3102,
        104300 + 235500,
        47070,
        309 + 122,
        1128 + 59,
    ],
}
fig, ax = plt.subplots(figsize=(11, 4.8))
names = list(cpu)
left = np.zeros(len(names))
cols = ["0.7", C[0], C[1], C[2], C[3]]
for k, ph in enumerate(phases):
    vals = np.array([cpu[n][k] for n in names]) / 1e6
    ax.barh(names, vals, left=left, color=cols[k], label=ph, edgecolor="k", lw=0.4)
    left += vals
wall = ["15.4 h", "4.0 h", "~55 min"]
for i, n in enumerate(names):
    ax.text(
        left[i] + 0.06, i, f"{left[i]:.2f}M CPU-s, {wall[i]}", va="center", fontsize=12
    )
ax.set_xlabel("CPU-s [millions]")
ax.set_xlim(0, 9.3)
ax.invert_yaxis()
ax.tick_params(axis="y", labelsize=12)
ax.legend(fontsize=11, loc="lower right")
fig.tight_layout()
plot_tools.save_pdf_and_png(OUT, "phases_cpu_recipe", fig)
plt.close(fig)
print("ok")
