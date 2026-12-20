#!/usr/bin/env python3
"""plot_retime.py: loss - E1's minimum vs iteration, vs cumulative wall [h] and vs cumulative CPU-s (perf task-clock)
for the HARD-RULE recipe runs (R100/R150/R200 = GN capped at N it -> preconditioned exact leg; X40 = exact cold 40 it ->
same leg) with E1 and E0 (cold exact, 261218-timed-fits, also alone on 0-127) as references. Time origin of each
leg = 'Perform iterative fit' (so a warm leg's time includes the preconditioner reference Hessian; setup/cache load
excluded). Host python with wums on PYTHONPATH."""
import argparse, glob, os, sys
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from plot_output import save_plot

C = "/ceph/submit/data/group/cms/store/user/lavezzo/alphaS"
R = f"{C}/261219_recipe_retime"
EMIN = 367.1377217728


def series(d, lab):
    log = sorted(glob.glob(f"{d}/fit_{lab}_*.log"))[-1]
    ps = ta = None
    it = []
    t = []
    L = []
    for line in open(log, errors="replace"):
        if "perf_start_epoch=" in line:
            ps = float(line.split("=")[1])
        if "Perform iterative fit" in line and ta is None:
            ta = float(line.split()[0])
        if "callbacks.py: Iteration" in line:
            it.append(int(line.split("Iteration ")[1].split(":")[0]))
            L.append(float(line.split("loss ")[1].split()[0]))
            t.append(float(line.split()[0]))
    tc, cc = [], []
    for line in open(f"{d}/perf_interval.csv"):
        q = line.strip().split(",")
        if len(q) > 3 and q[3].startswith("task-clock"):
            tc.append(ps + float(q[0]))
            cc.append(float(q[1]) / 1000)
    tc, cc = np.array(tc), np.cumsum(cc)
    t = np.array(t)
    cpu = np.interp(t, tc, cc) - np.interp(ta, tc, cc)
    return np.array(it), (t - ta) / 3600.0, cpu, np.array(L) - EMIN


def chain(g, w):
    ig, wg, cg, lg = g
    iw, ww, cw, lw = w
    return (
        np.concatenate([ig, iw + ig[-1] + 1]),
        np.concatenate([wg, ww + wg[-1]]),
        np.concatenate([cg, cw + cg[-1]]),
        np.concatenate([lg, lw]),
    )


ap = argparse.ArgumentParser()
ap.add_argument(
    "-o",
    "--outdir",
    default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
)
args = ap.parse_args()
S = {
    "E0 exact cold (F build)": (series(f"{C}/261218_timed_fits/E0", "E0"), "grey"),
    "E1 exact cold (MPH)": (series(f"{C}/261218_timed_fits/E1", "E1"), "k"),
}
cols = {"X40": "C3", "R100": "C0", "R150": "C2", "R200": "C1"}
labs = {
    "X40": "X40: exact cold 40 it, then precond exact",
    "R100": "R100: GN 100 it, then precond exact",
    "R150": "R150: GN 150 it, then precond exact",
    "R200": "R200: GN 200 it, then precond exact",
}
for k in ["R100", "R150", "R200", "X40"]:
    a, b = (f"{k}c" if k == "X40" else f"{k}g"), f"{k}x"
    if glob.glob(f"{R}/{a}/fit_{a}_*.log") and glob.glob(f"{R}/{b}/fit_{b}_*.log"):
        S[labs[k]] = (chain(series(f"{R}/{a}", a), series(f"{R}/{b}", b)), cols[k])
fig, ax = plt.subplots(1, 3, figsize=(18, 5.2))
for k, ((i, w, c, l), col) in S.items():
    y = np.maximum(l, 1e-9)
    ax[0].plot(i, y, color=col, label=k, lw=1.3)
    ax[1].plot(w, y, color=col, lw=1.3)
    ax[2].plot(c / 1e6, y, color=col, lw=1.3)
for a in ax:
    a.set_yscale("log")
    a.set_ylim(1e-9, 1e5)
    a.axhline(1e-4, color="grey", lw=0.5, ls=":")
    a.grid(alpha=0.3)
    a.set_ylabel("loss - 367.1377217728 (E1 minimum)")
ax[1].set_xscale("log")
ax[2].set_xscale("log")
ax[0].set_xlabel("trust-constr iteration (exact leg appended after the first leg)")
ax[1].set_xlabel(
    "minimisation wall [h] (from 'Perform iterative fit'; warm legs incl. reference Hessian)"
)
ax[2].set_xlabel("minimisation CPU [1e6 CPU-s] (perf task-clock)")
ax[0].legend(fontsize=8.5)
fig.suptitle(
    "MPH, real card (blinded), --constraints --lattice; every run alone on cores 0-127, THP off, membind 0, threads=128",
    fontsize=11,
)
fig.tight_layout()
save_plot(
    outdir=args.outdir,
    basename="loss_vs_time_recipes",
    fig=fig,
    args=args,
    meta_info={"runs": list(S), "emin": EMIN},
)
