#!/usr/bin/env python3
"""plot_convergence.py: loss - 367.13772 (E1's minimum) vs iteration (left) and vs cumulative minimisation CPU-s
(perf task-clock, right) for E1, G3, B1, B2, G3->A (A's iterations/CPU appended after G3's 600). Run on the host
with wums on PYTHONPATH. CPU-s per run come from different node conditions (E1/G3 alone on 0-127; B1, A concurrent
cross-NUMA set; B2 alone-ish on 0-127 with the node at load ~385), see the logbook."""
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
    "B1": f"{C}/261219_gn_convergence/B1",
    "B2": f"{C}/261219_gn_convergence/B2",
    "A": f"{C}/261219_gn_convergence/A",
}
EMIN = 367.13772177


def series(d, lab):
    log = sorted(glob.glob(f"{d}/fit_{lab}_*.log"))[-1]
    ps = None
    it = []
    t = []
    L = []
    for line in open(log, errors="replace"):
        if "perf_start_epoch=" in line:
            ps = float(line.split("=")[1])
        if "callbacks.py: Iteration" in line:
            p = line.split()
            it.append(int(line.split("Iteration ")[1].split(":")[0]))
            L.append(float(line.split("loss ")[1].split()[0]))
            t.append(float(p[0]))
    tc, cc = [], []
    for line in open(f"{d}/perf_interval.csv"):
        q = line.strip().split(",")
        if len(q) > 3 and q[3].startswith("task-clock"):
            tc.append(ps + float(q[0]))
            cc.append(float(q[1]) / 1000)
    tc, cc = np.array(tc), np.cumsum(cc)
    cpu = np.interp(t, tc, cc) - np.interp(t[0], tc, cc)
    return np.array(it), cpu, np.array(L) - EMIN


ap = argparse.ArgumentParser()
ap.add_argument(
    "-o",
    "--outdir",
    default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
)
args = ap.parse_args()
S = {k: series(v, k) for k, v in RUNS.items()}
ia, ca, la = S.pop("A")
ig, cg, lg = S["G3"]
S["G3 -> A (exact, warm)"] = (ia + ig[-1] + 1, ca + cg[-1], la)
fig, ax = plt.subplots(1, 2, figsize=(13, 5))
sty = {
    "E1": ("k", "-"),
    "G3": ("C0", "-"),
    "B1": ("C1", "-"),
    "B2": ("C2", "-"),
    "G3 -> A (exact, warm)": ("C3", "-"),
}
lab = {
    "E1": "E1 exact, cold",
    "G3": "G3 GN, cold (barrier0 0.1)",
    "B1": "B1 GN, barrier0 1e-3",
    "B2": "B2 GN, barrier0 1e-4",
    "G3 -> A (exact, warm)": "G3 then A (exact, warm from G3)",
}
for k, (i, c, l) in S.items():
    col, ls = sty[k]
    ax[0].plot(i, np.maximum(l, 1e-9), color=col, ls=ls, label=lab[k])
    ax[1].plot(c / 1e6, np.maximum(l, 1e-9), color=col, ls=ls, label=lab[k])
for a in ax:
    a.set_yscale("log")
    a.set_ylim(1e-9, 1e4)
    a.axhline(0.01, color="grey", lw=0.5, ls=":")
    a.grid(alpha=0.3)
    a.set_ylabel("loss - 367.13772 (E1 minimum)")
ax[0].set_xlabel("trust-constr iteration (A: after G3's 600)")
ax[1].set_xlabel("cumulative minimisation CPU [1e6 CPU-s]")
ax[0].legend(fontsize=9)
ax[1].set_title("CPU-s: different node conditions per run (see logbook)", fontsize=9)
fig.suptitle(
    "MPH, real card, --constraints --lattice: distance to the exact minimum",
    fontsize=11,
)
fig.tight_layout()
save_plot(
    outdir=args.outdir,
    basename="convergence_loss",
    fig=fig,
    args=args,
    meta_info={"runs": RUNS, "emin": EMIN},
)
