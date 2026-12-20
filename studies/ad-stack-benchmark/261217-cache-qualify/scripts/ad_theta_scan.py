"""Frozen-node live AD values at several theta of the HQ window/scale coordinates on the 5 cheap reference
bins, to compare with the native card changes (live_hq_<tag>.npz): is native factor 2 = AD theta 1 or theta 2?
"""

import contextlib, io, sys
import numpy as np
from wremnants.postprocessing.scetlib_ad.xsec_backend import configure

card, cache, out = sys.argv[1:4]
BINS = np.array(
    [
        [60, 120, 0.0, 0.15, 1.5, 2.0],
        [60, 120, 0.0, 0.15, 4.5, 5.0],
        [60, 120, 1.8, 2.0, 8.5, 9.0],
        [60, 120, 0.9, 1.1, 30.0, 31.0],
        [60, 120, 2.0, 2.5, 80.0, 90.0],
    ],
    float,
)
with contextlib.redirect_stdout(io.StringIO()):
    _, s = configure(card, 5)
pieces = s.sub_pieces()


def val(over):
    v = np.zeros(len(BINS))
    for pc in pieces:
        nm = list(pc.gradient_param_names())
        q = np.asarray(pc.gradient_central(), float)
        for k, x in over.items():
            if k in nm:
                q[nm.index(k)] = x
        v += np.asarray(pc.sigma_binned_batch(BINS, q, None)[0])
    return v


R = {"bins": BINS, "A": val({})}
for n in ("hq_mum_b", "hq_mum_c", "hq_blend", "hq_blend_c"):
    for th in (0.05, -0.05, 0.5, 1.0, 2.0):
        R[f"{n}_{th:g}"] = val({n: th})
    fd = (R[f"{n}_0.05"] - R[f"{n}_-0.05"]) / 0.1 / R["A"]
    print(
        n,
        "AD FD dlnsig",
        np.array2string(fd, precision=3),
        "| AD theta 0.5/1/2 rel:",
        *[
            np.array2string(R[f"{n}_{t:g}"] / R["A"] - 1, precision=3)
            for t in (0.5, 1.0, 2.0)
        ],
        flush=True,
    )
np.savez(out, **R)
