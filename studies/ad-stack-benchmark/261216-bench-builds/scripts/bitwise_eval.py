#!/usr/bin/env python3
"""Evaluate one cache shard with whatever SCETlib build is on PYTHONPATH and save every output.

Run inside the v69 container after `source <bench-scetlib-X>/setup.sh` (and optionally an overlay dir
prepended to PYTHONPATH for !43 / !43+!47), with bench-wrem on PYTHONPATH for xsec_backend.

Call sequence (one process, one load), chosen to touch every code path the benchmark components change:
  1. values_and_jacobian(p0)            p0 = the cache anchor
  2. values_and_jacobian(p1)            p1 = anchor + small fixed offset in every parameter (away from the
                                        anchor: scales move, so !49's muF-fit sharing is exercised)
  3. hvp(p1, v1); 4. hvp(p1, v2)        two directions at one point (!50 reuses FO Hessian columns on the
                                        2nd; !43 keeps both in its memo)
  5. hvp(p1, v1) again                  (!43 memo hit)
  6. hessian(p1)                        dense clad Hessian: n_params = 65 > 24 -> the *_h65 range
  7. values_and_jacobian(p0) again      step back to the anchor (!49: no refit on step-back)
Timings are printed for orientation only: NOT a benchmark (shared node, no pinning discipline).
"""
import argparse
import os
import time

import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("--shard", required=True)
ap.add_argument("--conf", required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--threads", type=int, default=16)
ap.add_argument("--label", default="")
args = ap.parse_args()

import scetlib_tf  # noqa: E402

from wremnants.postprocessing.scetlib_ad import xsec_backend  # noqa: E402

print(f"[{args.label}] scetlib_tf from {scetlib_tf.__file__}", flush=True)
print(f"[{args.label}] SCETLIB_SRC={os.environ.get('SCETLIB_SRC')}", flush=True)
print(
    f"[{args.label}] SCETLIB_MUF_SHARED={os.environ.get('SCETLIB_MUF_SHARED', '<unset>')}",
    flush=True,
)

t0 = time.time()
sx = xsec_backend.ScetlibADXsec(args.conf, args.shard, threads=args.threads)
fn = sx.tf_fn
P = sx.n_params
print(
    f"[{args.label}] loaded {sx.n_bins} bins, n_params={P} in {time.time()-t0:.1f} s",
    flush=True,
)
names = list(sx.param_names)

p0 = np.array(sx.anchor, dtype=np.float64)
rng = np.random.default_rng(20261216)
u = rng.uniform(-1.0, 1.0, size=P)
scale = np.full(P, 0.02)
for i, n in enumerate(names):
    if n == "alphas":
        scale[i] = 0.001
p1 = p0 + scale * u
v1 = rng.standard_normal(P)
v2 = rng.standard_normal(P)

out = dict(names=np.array(names), p0=p0, p1=p1, v1=v1, v2=v2)
steps = [
    ("vg_p0", lambda: fn.values_and_jacobian(p0)),
    ("vg_p1", lambda: fn.values_and_jacobian(p1)),
    ("hvp1_p1", lambda: fn.hvp(p1, v1)),
    ("hvp2_p1", lambda: fn.hvp(p1, v2)),
    ("hvp1b_p1", lambda: fn.hvp(p1, v1)),
    ("hess_p1", lambda: fn.hessian(p1)),
    ("vg_p0_back", lambda: fn.values_and_jacobian(p0)),
]
for name, f in steps:
    t = time.time()
    r = f()
    dt = time.time() - t
    if isinstance(r, tuple):
        out[name + "_val"] = np.array(r[0])
        out[name + "_jac"] = np.array(r[1])
        print(f"[{args.label}] {name}: {dt:.2f} s  val[0]={r[0][0]:.17g}", flush=True)
    else:
        out[name] = np.array(r)
        print(f"[{args.label}] {name}: {dt:.2f} s  shape={np.shape(r)}", flush=True)
np.savez(args.out, **out)
print(f"[{args.label}] wrote {args.out}", flush=True)
