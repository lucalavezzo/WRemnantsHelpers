"""Raw cache Jacobian at the anchor, per parameter (no card, no fold): the cache-level form of
SCETlibADParamModel._check_no_inert_params (which applies max|J_col| <= 1e-12 * max|J| on the FOLDED Jacobian).
Usage: jac_at_anchor.py <cache.npz> <cache.conf> [threads]"""

import sys, time, json
import numpy as np
from wremnants.postprocessing.scetlib_ad.xsec_backend import ScetlibADXsec

cache, conf = sys.argv[1], sys.argv[2]
thr = int(sys.argv[3]) if len(sys.argv) > 3 else 16
t0 = time.time()
x = ScetlibADXsec(conf, cache, threads=thr)
print(f"loaded in {time.time()-t0:.1f}s; {len(x.param_names)} params")
p0 = np.load(cache)["anchor"].astype(np.float64)
t0 = time.time()
v, J = x.values_and_jacobian(p0)
v = np.asarray(v, dtype=np.float64)
J = np.asarray(J, dtype=np.float64)
print(
    f"values_and_jacobian in {time.time()-t0:.1f}s; v {v.shape} J {J.shape}; v range {v.min():.4g} .. {v.max():.4g}, nonfinite {np.sum(~np.isfinite(v))}/{np.sum(~np.isfinite(J))}"
)
scale = np.max(np.abs(J))
rel = J / v[:, None]  # relative response per unit parameter
out = {}
print(
    f'{"param":22s} {"max|J|/max|J|all":>18s} {"max|dlnsigma|":>14s} {"rms dlnsigma":>13s} {"#bins nonzero":>13s} inert?'
)
for i, n in enumerate(x.param_names):
    m = np.max(np.abs(J[:, i]))
    r = np.abs(rel[:, i])
    inert = m <= 1e-12 * scale
    out[str(n)] = dict(
        max_abs=float(m),
        frac=float(m / scale),
        max_rel=float(r.max()),
        rms_rel=float(np.sqrt(np.mean(r**2))),
        nnz=int(np.sum(np.abs(J[:, i]) > 0)),
        inert=bool(inert),
    )
    print(
        f'{n:22s} {m/scale:18.3e} {r.max():14.3e} {np.sqrt(np.mean(r**2)):13.3e} {out[str(n)]["nnz"]:13d} {"INERT" if inert else ""}'
    )
json.dump(out, open(sys.argv[4] if len(sys.argv) > 4 else "/dev/null", "w"), indent=1)
