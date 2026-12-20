"""A minimal SYNTHETIC gen-level rabbit card for a SCETlib-AD cache (benchmark use only).

One channel whose axes are the cache's own (qT, |Y|) grid (qT first, as GenFold expects),
one process, flat yields, data = the yields (Asimov at the anchor, where the param model's
ratio is exactly 1), bin-by-bin stat on (sumw2 = yields), no systematics. It lets the real
rabbit Fitter + SCETlibADParamModel(gen_level=1) be built before the production card exists.

What it does NOT reproduce of a production reco card (state this next to any number):
no response-matrix fold, no experimental nuisances (a real card's tape.jacobian walks
thousands of zero-seed rows, ~13 ms each upstream; 3721 rows took 49 s), and the yields are
flat rather than the MC spectrum (affects the loss value/curvature, not the SCETlib call cost).

    make_gen_card.py --cache <cache.npz> --out <dir>/card.hdf5 [--proc Zmumu] [--yield 1e5]
"""

import argparse
import os

import hist
import numpy as np

ap = argparse.ArgumentParser(description=__doc__)
ap.add_argument("--cache", required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--proc", default="Zmumu")
ap.add_argument("--yield", dest="yld", type=float, default=1e5)
a = ap.parse_args()

with np.load(a.cache, allow_pickle=False) as d:
    bins = np.asarray(d["bins"], dtype=np.float64)
y_edges = np.array(sorted(set(np.abs(bins[:, 2])) | set(np.abs(bins[:, 3]))))
qt_edges = np.array(sorted(set(bins[:, 4]) | set(bins[:, 5])))
n_cells = (len(qt_edges) - 1) * (len(y_edges) - 1)
signed = bool((bins[:, 3] <= 0).any())
if bins.shape[0] != n_cells * (2 if signed else 1):
    raise SystemExit(
        f"cache bins ({bins.shape[0]}) do not tile a rectangular grid "
        f"({len(qt_edges) - 1} qT x {len(y_edges) - 1} |Y|)"
    )

from rabbit import tensorwriter  # noqa: E402

axes = [
    hist.axis.Variable(qt_edges, name="ptVgen", underflow=False, overflow=False),
    hist.axis.Variable(y_edges, name="absYVgen", underflow=False, overflow=False),
]
h = hist.Hist(*axes, storage=hist.storage.Weight())
h.values()[...] = a.yld
h.variances()[...] = a.yld
hd = hist.Hist(*axes, storage=hist.storage.Weight())
hd.values()[...] = a.yld
hd.variances()[...] = a.yld

w = tensorwriter.TensorWriter()
w.add_channel(h.axes, "ch0")
w.add_data(hd, "ch0")
w.add_process(h, a.proc, "ch0", signal=True)
os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
outdir, name = os.path.split(os.path.abspath(a.out))
w.write(
    outfolder=outdir,
    outfilename=name.replace(".hdf5", ""),
    meta_data_dict={
        "synthetic_benchmark_card": True,
        "cache": os.path.abspath(a.cache),
    },
)
print(
    f"wrote {a.out}: {len(qt_edges) - 1} qT x {len(y_edges) - 1} |Y| gen bins, process {a.proc}"
)
