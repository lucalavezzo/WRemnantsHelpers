#!/usr/bin/env python3
"""compare_sat.py: S0 vs S1 projected-saturated sub-fit end points (and each vs its main-fit start). v69 container.
End points: snapshot_fitresults_<R>_sat_saturated_Project_ch0_ptll.hdf5 ("converged" write). sigma: sqrt(diag) of E0's
post-fit covariance for every parameter the main fit has; the sub-fit's extra per-bin ptll parameters (not in the
main fit) are compared in absolute units. Only differences are printed (blinding)."""
import h5py, numpy as np, sys
from wums import ioutils

C = "/ceph/submit/data/group/cms/store/user/lavezzo/alphaS"


def snap(p):
    h = h5py.File(p, "r")
    return [
        n.decode() if isinstance(n, bytes) else str(n) for n in h["parms"][...]
    ], np.array(h["x"][...])


def get(x):
    return x.get() if hasattr(x, "get") else x


R0 = ioutils.pickle_load_h5py(
    h5py.File(f"{C}/261218_timed_fits/E0/fitresults_E0.hdf5", "r")["results"]
)
mn, _ = snap(f"{C}/261218_timed_fits/E0/snapshot_fitresults_E0.hdf5")
sig = dict(
    zip(mn, np.sqrt(np.clip(np.diag(np.asarray(get(R0["cov"]).values())), 0, None)))
)


def cmp(la, pa, lb, pb):
    na, xa = snap(pa)
    nb, xb = snap(pb)
    ib = {n: i for i, n in enumerate(nb)}
    z, extra = {}, {}
    for i, n in enumerate(na):
        if n not in ib:
            continue
        d = xa[i] - xb[ib[n]]
        if n in sig and sig[n] > 0:
            z[n] = d / sig[n]
        elif n not in sig:
            extra[n] = d
    top = sorted(z, key=lambda k: -abs(z[k]))[:6]
    print(
        f"== {la} - {lb}: {len(z)} params in E0-sigma units, max |dx|/sigma {max(abs(v) for v in z.values()):.3e}; "
        f"d(alphaS)/sigma {z.get('alphaS', float('nan')):+.3e}"
    )
    print("   largest: " + ", ".join(f"{k} {z[k]:+.3e}" for k in top))
    if extra:
        e = np.array(list(extra.values()))
        print(
            f"   {len(extra)} sub-fit-only params: max |dx| {np.abs(e).max():.3e} (raw units); e.g. {list(extra)[:2]}"
        )
    only = [n for n in na if n not in ib]
    if only:
        print(f"   params only in {la}: {len(only)}")


B = f"{C}/261219_saturated_subfit"
sp = lambda R: f"{B}/{R}/snapshot_fitresults_{R}_sat_saturated_Project_ch0_ptll.hdf5"
runs = sys.argv[1:] or ["S1", "S0"]
src = {
    "S1": f"{C}/261218_timed_fits/E1/snapshot_fitresults_E1.hdf5",
    "S0": f"{C}/261218_timed_fits/E0/snapshot_fitresults_E0.hdf5",
}
for R in runs:
    cmp(
        f"{R} sub-fit end",
        sp(R),
        f"its start ({'E1' if R=='S1' else 'E0'} minimum)",
        src[R],
    )
if "S0" in runs and "S1" in runs:
    cmp("S1 sub-fit end", sp("S1"), "S0 sub-fit end", sp("S0"))
