#!/usr/bin/env python3
"""plot_sat.py: the projected-saturated sub-fit's loss vs iteration, wall and CPU-s for S1 (MPH + !43, warm from E1)
and S0 (F, warm from E0), from timing_<R>.json written by analyze_sat.py. y = loss - that run's own final loss.
Time origin = 'trust-constr start loss' (preconditioner reference Hessian excluded; it is its own phase in the table).
"""
import argparse, json, os, sys
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from plot_output import save_plot

T = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ap = argparse.ArgumentParser()
ap.add_argument("--runs", nargs="+", default=["S1", "S0"])
ap.add_argument("-o", "--outdir", default=T)
args = ap.parse_args()
lab = {
    "S1": "S1: MPH + !43 (E1's stack), warm from E1",
    "S0": "S0: F (baseline), warm from E0",
}
col = {"S1": "C0", "S0": "C3"}
fig, ax = plt.subplots(1, 3, figsize=(18, 5.2))
meta = {}
for R in args.runs:
    p = f"{T}/timing_{R}.json"
    if not os.path.exists(p):
        continue
    X = json.load(open(p))[R]
    it = np.array(X["iters"])
    i, w, c, L = it[:, 0], it[:, 1] / 3600, it[:, 2] / 1e6, it[:, 3]
    fmin = L[-1]
    y = np.maximum(L - fmin, 1e-9)
    meta[R] = {"final_loss": fmin, "n_iter": int(i[-1])}
    ax[0].plot(i, y, color=col[R], lw=1.4, label=f"{lab[R]} (final loss {fmin:.8f})")
    ax[1].plot(w, y, color=col[R], lw=1.4)
    ax[2].plot(c, y, color=col[R], lw=1.4)
for a in ax:
    a.set_yscale("log")
    a.set_ylim(1e-9, 1e2)
    a.grid(alpha=0.3)
    a.set_ylabel("loss - own final loss")
ax[0].set_xlabel("trust-constr iteration (sub-fit)")
ax[1].set_xlabel(
    "sub-fit wall [h] (from 'trust-constr start loss'; preconditioner excluded)"
)
ax[2].set_xlabel("sub-fit CPU [1e6 CPU-s] (perf task-clock)")
ax[0].legend(fontsize=9)
fig.suptitle(
    "Projected ptll saturated sub-fit (fitterAD saturated step: warm, full spectral precond, gtol 1e-5); real card, blinded; "
    "alone on cores 0-127, THP off, membind 0, threads=128",
    fontsize=10,
)
fig.tight_layout()
save_plot(
    outdir=args.outdir,
    basename="subfit_loss_vs_time",
    fig=fig,
    args=args,
    meta_info=meta,
)
