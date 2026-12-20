#!/usr/bin/env python3
"""Compare the fitterAD two-leg runs (DEF, GN) with E1 (261218-timed-fits). Run in the v69 container (wums + h5py).
Adapted from 261218-timed-fits/scripts/compare_minima.py. Positions: end-of-minimisation snapshots (leg 2's for the
two-leg runs). sigma = E1's post-fit sqrt(diag cov). Differences only (blinded: no absolute alpha_s printed).
Loss: the LAST scipy 'fun:' in each log (for a two-leg run, leg 2's; leg 1's is printed too).
Post-fit comparison: sigma ratios, covariance, impacts (trad + global, per-parameter and grouped; alphaS row too).
"""
import ast, glob, os, re, sys
import h5py
import numpy as np
from wums import ioutils

E1 = "/ceph/submit/data/group/cms/store/user/lavezzo/alphaS/261218_timed_fits/E1"
B = "/ceph/submit/data/group/cms/store/user/lavezzo/alphaS/261220_fitterad_two_leg"
ANSI = re.compile(r"\x1b\[[0-9;]*m")


def log_info(lg):
    funs, stats = [], []
    for l in open(lg, errors="replace"):
        l = ANSI.sub("", l)
        m = re.search(r"minimizer status: (\{.*\}) \(diagnostic", l)
        if m:
            try:
                stats.append(ast.literal_eval(m.group(1).replace("inf", "1e999")))
            except Exception:
                stats.append(None)
        m = re.match(r"\S+\s+fun: (\S+)", l)
        if m:
            funs.append(float(m.group(1)))
    return funs, stats


def snap(f):
    h = h5py.File(f, "r")
    return [
        n.decode() if isinstance(n, bytes) else str(n) for n in h["parms"][...]
    ], np.array(h["x"][...])


def results(f):
    h = h5py.File(f, "r")
    return ioutils.pickle_load_h5py(h["results"]) if "results" in h else None


def get(p):
    return p.get() if hasattr(p, "get") else p


names, xr = snap(f"{E1}/snapshot_fitresults_E1.hdf5")
R = results(f"{E1}/fitresults_E1.hdf5")
cov = np.asarray(get(R["cov"]).values())
sig = np.sqrt(np.clip(np.diag(cov), 0, None))
ok = sig > 0
ia = names.index("alphaS")
fr, sr = log_info(sorted(glob.glob(f"{E1}/fit_E1_*.log"))[-1])
print(
    f"E1: loss {fr[-1]!r} status {sr[-1]['status']} nit {sr[-1]['nit']} constraint values {sr[-1]['constraint_values']}"
)
print(f"E1 result keys: {sorted(R.keys())}")
for V in sys.argv[1:] or ["DEF", "GN"]:
    d0 = f"{B}/{V}"
    funs, stats = log_info(sorted(glob.glob(f"{d0}/run_{V}_*.log"))[-1])
    n2, x = snap(f"{d0}/snapshot_fitresults_{V}.hdf5")
    assert n2 == names, f"{V}: parameter list differs"
    z = np.zeros_like(x)
    z[ok] = (x - xr)[ok] / sig[ok]
    top = np.argsort(-np.abs(z))[:5]
    print(
        f"\n== {V} vs E1: dloss {funs[-1] - fr[-1]:+.3e} (loss {funs[-1]!r}); legs: "
        + "; ".join(
            f"[status {s['status']} nit {s['nit']} '{s['message']}' fun-E1 {f - fr[-1]:+.4g}]"
            for s, f in zip(stats, funs)
        )
    )
    print(
        f"   max |dx|/sigma {np.abs(z).max():.3e}; d(alphaS)/sigma {z[ia]:+.3e}; frozen moved {int((np.abs((x-xr)[~ok]) > 0).sum())}"
    )
    print("   largest: " + ", ".join(f"{names[i]} {z[i]:+.2e}" for i in top))
    print(
        f"   leg-2 constraint values {stats[-1]['constraint_values']} warm legs {stats[-1].get('warm_start_legs')}"
    )
    RV = results(f"{d0}/fitresults_{V}.hdf5")
    if RV is None:
        print("   NO post-fit results")
        continue
    nv = list(np.array(get(RV["parms"]).axes["parms"]))
    assert nv == names
    cv = np.asarray(get(RV["cov"]).values())
    sv = np.sqrt(np.clip(np.diag(cv), 0, None))
    rat = sv[ok] / sig[ok] - 1
    m = np.outer(ok, ok)
    dc = np.abs(cv - cov)[m] / np.outer(sig, sig)[m]
    print(
        f"   sigma ratio - 1: max |.| {np.abs(rat).max():.2e} ({names[np.flatnonzero(ok)[np.argmax(np.abs(rat))]]}); "
        f"sigma(alphaS) ratio - 1 {sv[ia]/sig[ia]-1:+.2e}; cov max |dC_ij|/(s_i s_j) {dc.max():.2e}; edmval {RV.get('edmval')} (E1 {R.get('edmval')})"
    )
    missing = [k for k in R if k not in RV]
    print(f"   result keys missing vs E1: {missing}")
    for key in sorted(k for k in R if "impact" in k):
        if key not in RV:
            print(f"   {key}: MISSING")
            continue
        ha, hb = get(R[key]), get(RV[key])
        a, b = np.asarray(ha.values()), np.asarray(hb.values())
        if a.shape != b.shape:
            print(f"   {key}: shape {a.shape} vs {b.shape}")
            continue
        msg = f"   {key}: max |diff| / max |ref| {np.nanmax(np.abs(a-b))/np.nanmax(np.abs(a)):.2e}"
        try:
            ax0 = list(ha.axes[0])
            if "alphaS" in ax0:
                i = ax0.index("alphaS")
                ra = np.abs(b[i] - a[i]) / np.where(a[i] != 0, np.abs(a[i]), np.nan)
                msg += f"; alphaS row max rel diff {np.nanmax(ra):.2e}"
        except Exception:
            pass
        print(msg)
