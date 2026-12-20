#!/usr/bin/env python3
"""Compare bitwise_eval.py outputs of each variant against the reference (F).

    bitwise_compare.py <ref_tag> <tag> [<tag> ...]     (in the task dir; reads bitwise/<tag>_<shard>.npz)

Per output array: 'bitwise' if every element is identical (NaNs equal), else the max relative
difference max|a-b| / max|ref| over the array (relative to the array's own scale, so tiny entries
near zero do not dominate) and the max elementwise |a-b|/|ref| over entries with |ref| > 1e-12*max|ref|.
"""
import glob
import os
import sys

import numpy as np

task = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ref, tags = sys.argv[1], sys.argv[2:]
keys = [
    "vg_p0_val",
    "vg_p0_jac",
    "vg_p1_val",
    "vg_p1_jac",
    "hvp1_p1",
    "hvp2_p1",
    "hvp1b_p1",
    "hess_p1",
    "vg_p0_back_val",
    "vg_p0_back_jac",
]
for rf in sorted(glob.glob(f"{task}/bitwise/{ref}_job*.npz")):
    shard = os.path.basename(rf)[len(ref) + 1 : -4]
    R = np.load(rf)
    # internal consistency of the reference itself
    same = lambda a, b: np.array_equal(a, b, equal_nan=True)
    print(
        f"== shard {shard}  (ref {ref}: n_params={len(R['names'])}, "
        f"hvp1b==hvp1 {same(R['hvp1b_p1'], R['hvp1_p1'])}, "
        f"back==p0 {same(R['vg_p0_back_jac'], R['vg_p0_jac'])}, "
        f"hess.v1 vs hvp1 max rel {np.abs(np.einsum('nij,j->ni', R['hess_p1'], R['v1']) - R['hvp1_p1']).max() / np.abs(R['hvp1_p1']).max():.2e})"
    )
    for t in tags:
        f = f"{task}/bitwise/{t}_{shard}.npz"
        if not os.path.exists(f):
            print(f"  {t:14s} missing")
            continue
        T = np.load(f)
        assert same(T["p1"], R["p1"]) and list(T["names"]) == list(R["names"])
        cells = []
        for k in keys:
            a, b = R[k], T[k]
            if same(a, b):
                cells.append(f"{k}=bitwise")
            else:
                scale = np.abs(a).max()
                d = np.abs(a - b)
                big = np.abs(a) > 1e-12 * scale
                el = (d[big] / np.abs(a[big])).max() if big.any() else 0.0
                cells.append(f"{k}={d.max()/scale:.1e}(el {el:.1e})")
        print(f"  {t:14s} " + "  ".join(cells))
