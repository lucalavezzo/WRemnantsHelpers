#!/usr/bin/env python3
"""analyze_plot.py  (in the v69 container; PYTHONPATH = bench-wrem-c2 rabbit + wremnants + wums)

Per run (Dexact, DGN of this task; references E1, G3 from 261218-timed-fits and CE, CG from 261219-gn-convergence):
  log -> iterations, termination message, final loss, minimize() wall; time_v.txt -> wall, CPU-s, max RSS;
  endpoint (snapshot x) vs E1's minimum: max |dx|/sigma_E1 (sigma from E1's post-fit cov), alphaS dx/sigma;
  the three NP rows recomputed from the physical lambdas, and the C^2 wall penalty they give
  (sum_i P(-c_i; d_i) * exp(2 tau), tau = 8, the rows/scales of the c2 commit).
Writes table.json + loss-vs-time / loss-vs-iteration plots in the task dir."""
import argparse
import glob
import json
import os
import re
import sys

import h5py
import numpy as np

import wums.plot_tools  # noqa: F401  (sets the CMS style)
import matplotlib.pyplot as plt  # noqa: E402
from wums import output_tools, plot_tools  # noqa: E402

from wremnants.postprocessing.scetlib_ad import np_damping_wall as W  # noqa: E402
from wremnants.postprocessing.scetlib_ad import params as adp  # noqa: E402

CE = "/ceph/submit/data/group/cms/store/user/lavezzo/alphaS"
OUT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
E1 = f"{CE}/261218_timed_fits/E1"
LMIN = 367.13772179579087  # E0 converged minimum (E1 agrees)
TAU = 8.0
S = 0.02
DIRS = {
    "Dexact": f"{CE}/261219_c2_walls/Dexact",
    "DGN": f"{CE}/261219_c2_walls/DGN",
    "E1": E1,
    "G3": f"{CE}/261218_timed_fits/G3",
    "CE": f"{CE}/261219_gn_convergence/CE",
    "CG": f"{CE}/261219_gn_convergence/CG",
}
STYLE = {
    "E1": ("E1: exact, trust-constr + hard rows", "tab:blue", "-"),
    "G3": ("G3: GN, trust-constr + hard rows", "tab:green", "-"),
    "CE": ("CE: exact, trust-krylov, no rows", "tab:blue", ":"),
    "CG": ("CG: GN, trust-krylov, no rows", "tab:green", ":"),
    "Dexact": ("D-exact: exact, trust-krylov + C$^2$ wall", "k", "--"),
    "DGN": ("D-GN: GN, trust-krylov + C$^2$ wall", "tab:red", "--"),
}
ANCH = {"lambda2": 0.4, "lambda4": 0.4, "delta_lambda2": 0.0, "lambda2_nu": 0.15}
RX = re.compile(
    r"Iteration (\d+): loss ([0-9.eE+-]+)\s+\[dt=[0-9.]+s elapsed=([0-9.]+)s"
)


def phys(names, x):
    d = dict(zip(names, x))
    v = {n: ANCH[n] + adp.reparam(n)[1][0] * d[n] for n in ANCH}
    v.update(lambda_inf=1.0, lambda_inf_nu=None, lambda4_nu=0.0)
    return v


ROWS = [
    c
    for c in W.damping_conditions(
        "tanh_2_softplus", "tanh_2", np.inf, softplus_s=S, lambda_inf_ref=1.0
    )
    if c.label.startswith(("lambda2_nu", "3*lambda_inf", "b >= 0"))
]


def rows_and_penalty(v):
    vals, pen = [], 0.0
    for c in ROWS:
        val = float(c.value(v, W.numpy_relu2))
        vals.append(val)
        pen += float(W.c2_ramp(c.bound - val, W.NP_WALL_C2_DELTA / c.scale))
    return vals, pen * np.exp(2 * TAU)


def snap(path):
    with h5py.File(path) as f:
        return [n.decode() for n in f["parms"][:]], np.array(f["x"][:])


def e1_sigma():
    from rabbit import io_tools

    fr = io_tools.get_fitresult(f"{E1}/fitresults_E1.hdf5")
    names = list(fr["parms"].get().axes[0])
    return dict(zip(names, np.sqrt(np.diag(fr["cov"].get().values()))))


def parse_log(log):
    r = dict(iterations=None, final_loss=None, message=None, minimize_s=None)
    traj = []
    for line in open(log, errors="replace"):
        m = RX.search(line)
        if m:
            traj.append((int(m.group(1)), float(m.group(2)), float(m.group(3))))
        m = re.search(r"\[timing\] fitter.minimize\(\): ([0-9.]+) s", line)
        if m:
            r["minimize_s"] = float(m.group(1))
        m = re.search(r"minimizer status: (\{.*\})", line)
        if m:
            for k, pat in (
                ("nit", r"'nit': (\d+)"),
                ("message", r"'message': '([^']*)'"),
                ("restarts", r"'restarts': (\d+)"),
                ("status", r"'status': (-?\d+)"),
            ):
                mm = re.search(pat, line)
                if mm:
                    r[k] = mm.group(1)
        m = re.search(r"\[NPDampingWall\] (\d+) active condition", line)
        if m:
            r["wall_active_conditions"] = int(m.group(1))
    if traj:
        r["iterations"], r["final_loss"] = traj[-1][0], traj[-1][1]
    return r, traj


def time_v(path):
    d = {}
    if not os.path.exists(path):
        return d
    for line in open(path):
        if "Elapsed (wall" in line:
            s = 0.0
            for v in line.split(": ")[-1].strip().split(":"):
                s = s * 60 + float(v)
            d["wall_s"] = s
        if "User time" in line:
            d["user_s"] = float(line.split(": ")[-1])
        if "System time" in line:
            d["sys_s"] = float(line.split(": ")[-1])
        if "Maximum resident" in line:
            d["maxrss_gb"] = float(line.split(": ")[-1]) / 1048576
        if "Exit status" in line:
            d["exit"] = int(line.split(": ")[-1])
    if "user_s" in d:
        d["cpu_s"] = d["user_s"] + d.get("sys_s", 0.0)
    return d


def cpu_at_end_of_minimise(d, tmin):
    """CPU-s of the minimisation alone, from the 30 s sampler (utime+stime of the python process) at the
    sample closest to (first sample + minimise wall); None without a sampler."""
    f = f"{d}/sampler.txt"
    if not os.path.exists(f) or tmin is None:
        return None
    a = np.loadtxt(f, usecols=(0, 2), ndmin=2)
    if not len(a):
        return None
    t0 = a[0, 0]
    i = int(np.argmin(np.abs(a[:, 0] - (t0 + tmin))))
    return float(a[i, 1])


def main():
    sig = e1_sigma()
    n1, x1 = snap(f"{E1}/snapshot_fitresults_E1.hdf5")
    table, trajs = {}, {}
    for r, d in DIRS.items():
        logs = sorted(glob.glob(f"{d}/fit_{r}_*.log"))
        if not logs:
            continue
        res, traj = parse_log(logs[-1])
        trajs[r] = traj
        res.update(time_v(f"{d}/time_v.txt"))
        res["minimize_cpu_s_sampler"] = cpu_at_end_of_minimise(d, res.get("minimize_s"))
        sp = f"{d}/snapshot_fitresults_{r}.hdf5"
        if os.path.exists(sp):
            n, x = snap(sp)
            assert n == n1
            pull = np.array(
                [(a - b) / sig[k] if sig[k] > 0 else 0.0 for k, a, b in zip(n, x, x1)]
            )
            i = int(np.argmax(np.abs(pull)))
            res["max_abs_dx_over_sigma"] = float(abs(pull[i]))
            res["max_dx_param"] = n[i]
            res["alphaS_dx_over_sigma"] = float(pull[n.index("alphaS")])
            v = phys(n, x)
            res["np_phys"] = {k: round(float(v[k]), 6) for k in ANCH}
            res["rows"], res["wall_penalty"] = rows_and_penalty(v)
        if res.get("final_loss") is not None:
            res["dloss_vs_E1"] = res["final_loss"] - LMIN
        table[r] = res
    json.dump(table, open(f"{OUT}/table.json", "w"), indent=1, default=str)
    print(json.dumps(table, indent=1, default=str))

    for xkey, xlab, fn in (
        (2, "minimisation wall time [h]", "loss_vs_walltime"),
        (0, "iteration", "loss_vs_iteration"),
    ):
        fig, ax = plt.subplots(figsize=(10, 6.5))
        for r, traj in trajs.items():
            if not traj:
                continue
            lab, c, ls = STYLE[r]
            it, loss, t = zip(*traj)
            x = [tt / 3600 for tt in t] if xkey == 2 else it
            y = [max(lv - LMIN, 1e-9) for lv in loss]
            ax.plot(
                x,
                y,
                color=c,
                ls=ls,
                lw=1.8,
                label=f"{lab}: {len(it)} it, end {loss[-1] - LMIN:+.1e}",
            )
        ax.set_yscale("log")
        ax.set_ylim(1e-7, 2e5)
        ax.axhline(1e-4, color="0.6", lw=0.8)
        ax.text(
            0.98,
            1.2e-4,
            "convergence criterion Δloss = 1e-4",
            transform=ax.get_yaxis_transform(),
            ha="right",
            va="bottom",
            color="0.4",
            fontsize=10,
        )
        ax.set_xlabel(xlab)
        ax.set_ylabel(r"loss $-$ exact minimum (367.13772)")
        ax.legend(fontsize=9, loc="upper right")
        ax.set_title(
            "MPH stack, real card (blinded $\\alpha_S$), cold fits; "
            "values ≤ 1e-9 drawn at 1e-9",
            fontsize=10,
        )
        plot_tools.save_pdf_and_png(OUT, fn, fig)
        output_tools.write_index_and_log(
            OUT,
            fn,
            args=argparse.Namespace(),
            analysis_meta_info={"script": os.path.abspath(__file__)},
        )
        plt.close(fig)


main()
