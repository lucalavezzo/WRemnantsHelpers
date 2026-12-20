#!/usr/bin/env python3
"""Phase breakdown (CPU-s, wall) and peak memory of the ad-stack-benchmark fits, from 261218-timed-fits/timing_table.md
and the per-call table. The 'recipe' column = A'' minimisation (261219-gn-precond, NOT yet HARD-RULE timed) + E1's
post-fit phases (same build, same post-fit), so it is a projection for the post-fit part.
"""
import os
import wums.plot_tools  # noqa: F401
import matplotlib.pyplot as plt
import numpy as np
from wums import plot_tools

OUT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
phases = [
    "setup",
    "minimisation",
    "post-fit Hessian",
    "impacts (trad + global)",
    "hists + EDM",
]
cpu = {  # CPU-s
    "E0: F, exact": [14704, 6355226, 226099, 215021 + 69, 244885 + 75],
    "E1: MPH+!43, exact": [3102, 1756897, 47070, 309 + 122, 1128 + 59],
    "recipe: GN(200) -> precond exact\n(min. A''; post-fit = E1's)": [
        3102,
        131000 + 227000,
        47070,
        309 + 122,
        1128 + 59,
    ],
}
wall_h = {
    "E0: F, exact": [
        2.6 / 60,
        13.87,
        29.6 / 60,
        28.3 / 60 + 1.5 / 3600,
        32.1 / 60 + 1 / 3600,
    ],
    "E1: MPH+!43, exact": [
        64.3 / 3600,
        3.85,
        6.2 / 60,
        (4.4 + 1.3) / 3600,
        (15.1 + 0.9) / 3600,
    ],
}
colors = ["0.7", "tab:blue", "tab:orange", "tab:green", "tab:purple"]
fig, ax0 = plt.subplots(figsize=(11, 5.5))
axs = [ax0]
for ax, log in zip(axs, (False,)):
    names = list(cpu)
    left = np.zeros(len(names))
    for k, ph in enumerate(phases):
        vals = np.array([cpu[n][k] for n in names]) / 1e6
        ax.barh(
            names, vals, left=left, color=colors[k], label=ph, edgecolor="k", lw=0.4
        )
        left += vals
    for i, n in enumerate(names):
        ax.text(
            left[i] * (1.05 if log else 1.0) + (0 if log else 0.05),
            i,
            f"{left[i]:.2f}M",
            va="center",
            fontsize=10,
        )
    ax.set_xlabel("CPU-s [millions]" + (" (log)" if log else ""))
    if log:
        ax.set_xscale("log")
        ax.set_xlim(1e-3, 3e1)
        ax.set_yticklabels([])
    else:
        ax.set_xlim(0, 8.2)
ax = axs[0]
ax.legend(fontsize=9, loc="lower right")
ax.invert_yaxis()
fig.suptitle(
    "Full cold fit, CPU-s by phase (shared node; recipe minimisation not yet HARD-RULE timed)",
    fontsize=12,
)
plot_tools.save_pdf_and_png(OUT, "phases_cpu", fig)
plt.close(fig)

# post-fit only
fig, ax = plt.subplots(figsize=(9, 5))
pf = ["covariance\n(dense Hessian)", "impacts\n(trad + global)", "hists + EDM"]
x = np.arange(len(pf))
w = 0.38
e0 = np.array(cpu["E0: F, exact"][2:])
e1 = np.array(cpu["E1: MPH+!43, exact"][2:])
ax.bar(x - w / 2, e0, w, label="E0: F, exact (3 dense Hessians)", color="k")
ax.bar(
    x + w / 2, e1, w, label="E1: MPH + !43 (1 dense Hessian, memo)", color="tab:blue"
)
for xi, a, b in zip(x, e0, e1):
    ax.text(xi - w / 2, a * 1.15, f"{a/1e3:.0f}k", ha="center", fontsize=9)
    ax.text(xi + w / 2, b * 1.15, f"{b/1e3:.1f}k", ha="center", fontsize=9)
ax.set_yscale("log")
ax.set_ylim(50, 2e6)
ax.set_xticks(x)
ax.set_xticklabels(pf)
ax.set_ylabel("CPU-s")
ax.set_title(
    f"Post-fit: E0 {sum(e0)/1e3:.0f}k CPU-s (90 min) vs E1 {sum(e1)/1e3:.1f}k (6.5 min)",
    fontsize=11,
)
ax.legend(fontsize=9)
plot_tools.save_pdf_and_png(OUT, "postfit_cpu", fig)
plt.close(fig)

# memory
mem = [
    ("F (baseline)", 192, 197),
    ("M (!49)", 56, 65),
    ("P (!46)", 191, None),
    ("H (!50)", 192, None),
    ("MPH (all)", 58, 67),
]
fig, ax = plt.subplots(figsize=(9, 5))
x = np.arange(len(mem))
pc = [m[1] for m in mem]
ff = [m[2] if m[2] else 0 for m in mem]
ax.bar(x - w / 2, pc, w, label="per-call harness (peak RSS)", color="tab:gray")
ax.bar(
    x + w / 2,
    ff,
    w,
    label="full fit (peak RSS: E0 = F, G2 = M, E1 = MPH)",
    color="tab:blue",
)
for xi, a, b in zip(x, pc, ff):
    ax.text(xi - w / 2, a + 3, f"{a}", ha="center", fontsize=9)
    if b:
        ax.text(xi + w / 2, b + 3, f"{b}", ha="center", fontsize=9)
ax.set_xticks(x)
ax.set_xticklabels([m[0] for m in mem])
ax.set_ylabel("peak RSS [GB]")
ax.set_ylim(0, 230)
ax.set_title(
    "Peak memory: !49 (muF shared fits) is the memory change; node has 1.4 TB",
    fontsize=11,
)
ax.legend(fontsize=9)
plot_tools.save_pdf_and_png(OUT, "memory", fig)
plt.close(fig)
print("ok")
