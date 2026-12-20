"""Slack of each NPDomainConstraints row at the E1 minimum, in units of the row's post-fit sigma,
and the one-row barrier bias Delta(loss)(mu) = 0.5*(u-z)^2, u = z/2 + sqrt(z^2/4 + mu) (sigma units).
Reads E1's fitresults (theta values + cov); physical lambda = anchor + 0.5*theta (params.REPARAM 'unit');
anchors read off the start row values in the E1 log (lambda2 = lambda4 = 0.4, delta_lambda2 = 0, lambda2_nu = 0.15).
Run on the host: python3 slack_in_sigma.py (cd somewhere without a grp.py)."""

import sys

sys.path.insert(0, "/home/submit/lavezzo/alphaS/WRemnants/wums")
import h5py
import numpy as np
from wums import ioutils

F = "/ceph/submit/data/group/cms/store/user/lavezzo/alphaS/261218_timed_fits/E1/fitresults_E1.hdf5"
r = ioutils.pickle_load_h5py(h5py.File(F, "r")["results"])
ms = r["minimizer_status"]
p = r["parms"].get()
names = list(p.axes[0])
idx = {n: i for i, n in enumerate(names)}
th = p.values()
cov = r["cov"].get().values()
W = {"lambda2": 0.5, "lambda4": 0.5, "delta_lambda2": 0.5, "lambda2_nu": 0.1}
A = {"lambda2": 0.4, "lambda4": 0.4, "delta_lambda2": 0.0, "lambda2_nu": 0.15}
lam = {n: A[n] + W[n] * th[idx[n]] for n in W}
s, anchor = 0.02, 0.4
q = -np.expm1(-anchor / s)
t = anchor + s * np.log(q) + (lam["lambda2"] - anchor) / q
L2 = s * np.logaddexp(0, t / s)
print("physical lambdas", lam, "L2(0) =", L2)
print("row values (log):", ms["constraint_values"], "multipliers:", ms["multipliers"])
# gradients of each row w.r.t. theta of (lambda2_nu, lambda2, lambda4, delta_lambda2), by finite differences
order = ["lambda2_nu", "lambda2", "lambda4", "delta_lambda2"]
sel = [idx[n] for n in order]
C = cov[np.ix_(sel, sel)]


def rows(l):
    t = anchor + s * np.log(q) + (l["lambda2"] - anchor) / q
    L2 = s * np.logaddexp(0, t / s)
    b, qq = l["delta_lambda2"] / (s * q), l["lambda4"] / 0.5
    return np.array(
        [l["lambda2_nu"], 3 * l["lambda4"] + L2**3, b + qq + np.hypot(b, qq)]
    )


c0 = rows(lam)
J = np.zeros((3, 4))
for k, n in enumerate(order):
    l2 = dict(lam)
    h = 1e-6
    l2[n] += W[n] * h
    J[:, k] = (rows(l2) - c0) / h
sig = np.sqrt(np.einsum("ij,jk,ik->i", J, C, J))
z = c0 / sig
labels = ["lambda2_nu>=0", "cubic(Y=0)", "union b>=0 OR lambda4>=0"]
for lab, c, sg, zz in zip(labels, c0, sig, z):
    print(
        f"{lab:28s} value {c:.5g}  sigma {sg:.4g}  slack/sigma {zz:.3f}  dloss-to-face 0.5z^2 = {0.5*zz*zz:.4g}"
    )
# distance to the union corner (delta_lambda2 = lambda4 = 0) in the post-fit metric
d = np.array([0 - th[idx["lambda4"]], 0 - th[idx["delta_lambda2"]]]) + np.array(
    [-A["lambda4"] / 0.5, 0]
)
Cc = cov[
    np.ix_(
        [idx["lambda4"], idx["delta_lambda2"]], [idx["lambda4"], idx["delta_lambda2"]]
    )
]
print(
    "union corner: Mahalanobis distance (2 params, others fixed) =",
    float(np.sqrt(d @ np.linalg.solve(Cc, d))),
)
print(
    "delta_lambda2 / sigma =",
    lam["delta_lambda2"]
    / (0.5 * np.sqrt(cov[idx["delta_lambda2"], idx["delta_lambda2"]])),
)
zc = z[1]
for mu in [0.1, 0.02, 4e-3, 1e-3, 8e-4, 1e-4]:
    u = zc / 2 + np.sqrt(zc * zc / 4 + mu)
    print(
        f"barrier mu={mu:g}: cubic row held at {u:.4f} sigma (vs {zc:.4f}); one-row loss bias {0.5*(u-zc)**2:.3g}"
    )
