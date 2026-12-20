"""Merge a handful of bin shards into a small DEBUG cache, with the repo's own merge
(scetlib_cache.merge_bin_caches, what `condor_cache_build.py merge` calls for a PDF-dependent
cache) and the run's runcard copied beside it as <out>.conf (the consumer rebuilds the
calculation from it; the s24 run has no variations.conf).

    make_small_cache.py --out <dir>/cache.npz --runcard <run>/runcard.conf <shard.npz> ...

The shards must tile a rectangular (qT, |Y|) block for the synthetic gen card to fold onto.
"""

import argparse
import os
import shutil

import numpy as np

ap = argparse.ArgumentParser(description=__doc__)
ap.add_argument("--out", required=True)
ap.add_argument("--runcard", required=True)
ap.add_argument("shards", nargs="+")
a = ap.parse_args()

import scetlib_cache  # noqa: E402  (from the SCETlib tree's py/)

os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
scetlib_cache.merge_bin_caches([os.path.abspath(s) for s in a.shards], a.out)
shutil.copy2(a.runcard, a.out[: -len(".npz")] + ".conf")
with np.load(a.out, allow_pickle=False) as d:
    b = d["bins"]
    print(
        f"merged {len(a.shards)} shards -> {a.out}: {b.shape[0]} bins, "
        f"{len(d['names'])} params, |Y| edges {sorted(set(b[:, 2]) | set(b[:, 3]))}, "
        f"qT edges {sorted(set(b[:, 4]) | set(b[:, 5]))}"
    )
print("provenance scetlib_cache:", scetlib_cache.__file__)
