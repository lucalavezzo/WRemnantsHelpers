#!/usr/bin/env python3
"""Compare each L8 fit's end point to the reference (E0) fit. Run in the v69 container (wums + h5py).

Positions: the converged/final parameter snapshot of every fit (snapshot_fitresults_<V>.hdf5, written by rabbit at the
end of the minimisation, "(converged)" in the log; the GN fits crashed in the post-fit, so this is their only end
point). All five snapshots are in the same frame, so only DIFFERENCES are formed; no absolute alpha_s value is printed
(blinding: differences in sigma only).
Scale: sigma = sqrt(diag cov) of the reference's fitresults (the post-fit covariance; blinding does not touch it).
Loss: scipy's final fun from each log. Faces: rabbit's 'constraint_values' from the log's "minimizer status".
For a reference-quality comparison (both fits have results): sigma ratios, covariance (correlation-scaled), impacts.
"""
import argparse
import ast
import glob
import os
import re

import h5py
import numpy as np
from wums import ioutils

ap = argparse.ArgumentParser()
ap.add_argument(
    "--base",
    default="/ceph/submit/data/group/cms/store/user/lavezzo/alphaS/261218_timed_fits",
)
ap.add_argument("--ref", default="E0")
ap.add_argument("--variants", nargs="+", default=["G1", "G2", "G3", "E1"])
args = ap.parse_args()
ANSI = re.compile(r"\x1b\[[0-9;]*m")


def log_info(V):
    lg = sorted(glob.glob(os.path.join(args.base, V, f"fit_{V}_*.log")))[-1]
    fun, status = None, None
    for l in open(lg, errors="replace"):
        l = ANSI.sub("", l)
        m = re.search(r"minimizer status: (\{.*\}) \(diagnostic", l)
        if m:
            s = m.group(1).replace("inf", "1e999")
            try:
                status = ast.literal_eval(s)
            except Exception:
                status = None
        m = re.match(r"\S+\s+fun: (\S+)", l)
        if m and fun is None:
            fun = float(m.group(1))
    return fun, status


def snap(V):
    h = h5py.File(os.path.join(args.base, V, f"snapshot_fitresults_{V}.hdf5"), "r")
    names = [n.decode() if isinstance(n, bytes) else str(n) for n in h["parms"][...]]
    return names, np.array(h["x"][...])


def results(V):
    f = os.path.join(args.base, V, f"fitresults_{V}.hdf5")
    h = h5py.File(f, "r")
    if "results" not in h:
        return None
    return ioutils.pickle_load_h5py(h["results"])


def get(proxy):
    return proxy.get() if hasattr(proxy, "get") else proxy


names, xr = snap(args.ref)
R = results(args.ref)
cov = np.asarray(get(R["cov"]).values())
sig = np.sqrt(np.clip(np.diag(cov), 0, None))
ia = names.index("alphaS")
fun_r, st_r = log_info(args.ref)
print(
    f"reference {args.ref}: loss {fun_r!r}; faces (constraint values) {st_r and st_r.get('constraint_values')}; "
    f"multipliers {st_r and st_r.get('multipliers')}; status {st_r and st_r.get('status')} "
    f"optimality {st_r and st_r.get('optimality')} barrier {st_r and st_r.get('barrier_parameter')}"
)
print(
    f"  edmval {R.get('edmval')} n params {len(names)} floating (sigma>0) {(sig > 0).sum()}"
)
ok = sig > 0
for V in args.variants:
    n2, x = snap(V)
    assert n2 == names, f"{V}: parameter list differs"
    fun, st = log_info(V)
    d = x - xr
    z = np.zeros_like(d)
    z[ok] = d[ok] / sig[ok]
    top = np.argsort(-np.abs(z))[:6]
    print(
        f"\n== {V} vs {args.ref}: dloss {fun - fun_r:+.3e} (loss {fun!r}); status {st and st.get('status')} "
        f"nit {st and st.get('nit')} optimality {st and st.get('optimality')} barrier {st and st.get('barrier_parameter')}"
    )
    print(
        f"   max |dx|/sigma {np.abs(z).max():.3e}; d(alphaS)/sigma {z[ia]:+.3e}; "
        f"frozen params moved: {int((np.abs(d[~ok]) > 0).sum())}"
    )
    print("   largest: " + ", ".join(f"{names[i]} {z[i]:+.3f}" for i in top))
    print(
        f"   constraint values {st and st.get('constraint_values')} multipliers {st and st.get('multipliers')}"
    )
    RV = results(V)
    if RV is None:
        print(
            "   no post-fit results (post-fit crashed): no covariance / impacts to compare"
        )
        continue
    cv = np.asarray(get(RV["cov"]).values())
    sv = np.sqrt(np.clip(np.diag(cv), 0, None))
    rat = sv[ok] / sig[ok] - 1
    den = np.outer(sig, sig)
    m = np.outer(ok, ok)
    dc = np.abs(cv - cov)[m] / den[m]
    print(
        f"   sigma ratio - 1: max |.| {np.abs(rat).max():.2e}; sigma(alphaS) ratio - 1 {sv[ia]/sig[ia]-1:+.2e}; "
        f"cov max |dC_ij|/(s_i s_j) {dc.max():.2e}; edmval {RV.get('edmval')}"
    )
    for key in (
        "impacts",
        "global_impacts",
        "impacts_grouped",
        "global_impacts_grouped",
    ):
        if key in R and key in RV:
            a, b = np.asarray(get(R[key]).values()), np.asarray(get(RV[key]).values())
            if a.shape == b.shape:
                print(
                    f"   {key}: max |diff| / max |ref| {np.nanmax(np.abs(a-b))/np.nanmax(np.abs(a)):.2e}"
                )
