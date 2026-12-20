"""Frozen-node AD value at hq_mum_c = -1 and -2 on the 5 cheap bins (does theta = -2 reproduce the native NaN of
charm_mass_mum_factor = 0.5?)."""

import contextlib, io, sys
import numpy as np
from wremnants.postprocessing.scetlib_ad.xsec_backend import configure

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
    _, s = configure(sys.argv[1], 5)
for th in (0.0, -1.0, -2.0):
    v = 0.0
    for pc in s.sub_pieces():
        nm = list(pc.gradient_param_names())
        q = np.asarray(pc.gradient_central(), float)
        if "hq_mum_c" in nm:
            q[nm.index("hq_mum_c")] = th
        v = v + np.asarray(pc.sigma_binned_batch(BINS, q, None)[0])
    print("hq_mum_c", th, v, flush=True)
