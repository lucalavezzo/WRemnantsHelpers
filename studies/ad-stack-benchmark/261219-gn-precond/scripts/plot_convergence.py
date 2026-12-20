#!/usr/bin/env python3
"""plot_convergence.py: loss - E1's minimum vs iteration (left) and vs cumulative CPU-s (perf task-clock, right) for
E1 (exact cold), G3 (GN cold), G3 -> A (exact warm, unpreconditioned; 261219-gn-convergence), G3 -> Ap (exact warm,
full-scope spectral preconditioning) and G200 -> App (GN capped at 200 it, then the preconditioned exact leg).
Warm legs are appended after their GN leg; their CPU includes the preconditioner reference Hessian (plotted as a
horizontal CPU jump at the first warm iteration). CPU-s come from different node conditions (see the logbook).
Host python with wums on PYTHONPATH."""
import argparse, glob, os, sys
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from plot_output import save_plot

C = "/ceph/submit/data/group/cms/store/user/lavezzo/alphaS"
RUNS = {
    "E1": f"{C}/261218_timed_fits/E1",
    "G3": f"{C}/261218_timed_fits/G3",
    "A": f"{C}/261219_gn_convergence/A",
    "Ap": f"{C}/261219_gn_precond/Ap",
    "G200": f"{C}/261219_gn_precond/G200",
    "App": f"{C}/261219_gn_precond/App",
}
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
    t0 = ta if ta is not None else t[0]
    cpu = np.interp(t, tc, cc) - np.interp(t0, tc, cc)
    return np.array(it), cpu, np.array(L) - EMIN


ap = argparse.ArgumentParser()
ap.add_argument(
    "-o",
    "--outdir",
    default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
)
args = ap.parse_args()
R = {k: series(v, k) for k, v in RUNS.items() if glob.glob(f"{v}/fit_{k}_*.log")}


def chain(g, w):
    ig, cg, lg = R[g]
    iw, cw, lw = R[w]
    return (
        np.concatenate([ig, iw + ig[-1] + 1]),
        np.concatenate([cg, cw + cg[-1]]),
        np.concatenate([lg, lw]),
    )


S = {
    "E1 exact, cold": (R["E1"], "k"),
    "G3 GN, cold (600 it)": (R["G3"], "C0"),
    "G3 then A: exact warm, no precond": (chain("G3", "A"), "C3"),
    "G3 then A': exact warm + spectral precond": (chain("G3", "Ap"), "C2"),
}
if "App" in R:
    S["G200 then A'': GN 200 it, exact warm + precond"] = (chain("G200", "App"), "C1")
fig, ax = plt.subplots(1, 2, figsize=(13, 5))
for k, ((i, c, l), col) in S.items():
    ax[0].plot(i, np.maximum(l, 1e-9), color=col, label=k, lw=1.3)
    ax[1].plot(c / 1e6, np.maximum(l, 1e-9), color=col, label=k, lw=1.3)
for a in ax:
    a.set_yscale("log")
    a.set_ylim(1e-9, 1e4)
    a.axhline(1e-4, color="grey", lw=0.5, ls=":")
    a.grid(alpha=0.3)
    a.set_ylabel("loss - 367.1377217728 (E1 minimum)")
ax[0].set_xlabel("trust-constr iteration (warm legs after their GN leg)")
ax[1].set_xlabel("cumulative CPU [1e6 CPU-s] (warm legs incl. reference Hessian)")
ax[0].legend(fontsize=9)
ax[1].set_title("CPU-s: different node conditions per run (see logbook)", fontsize=9)
fig.suptitle(
    "MPH, real card, --constraints --lattice: GN leg + preconditioned exact leg",
    fontsize=11,
)
fig.tight_layout()
save_plot(
    outdir=args.outdir,
    basename="convergence_precond",
    fig=fig,
    args=args,
    meta_info={"runs": RUNS, "emin": EMIN},
)
