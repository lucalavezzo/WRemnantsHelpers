"""Structural check of a cache_to_theorycorr output: axes, vars, finiteness, central factor range, recorded config."""

import sys
import numpy as np
from wums import ioutils
from wremnants.utilities.io_tools import input_tools
import pickle, lz4.frame

d = pickle.load(lz4.frame.open(sys.argv[1]))
print("keys", list(d.keys()))
z = d["Z"]
for k, h in z.items():
    if hasattr(h, "axes"):
        print(
            k,
            [
                (
                    a.name,
                    a.size,
                    (
                        (float(a.edges[0]), float(a.edges[-1]))
                        if hasattr(a, "edges")
                        else None
                    ),
                )
                for a in h.axes
            ],
        )
        hv = h.values(flow=True)
        print(
            "  finite",
            np.all(np.isfinite(hv)),
            "nvars",
            h.axes["vars"].size if "vars" in h.axes.name else "-",
        )
        c = h[{"vars": "central"}].values() if "vars" in h.axes.name else h.values()
        print("  central factor range %.4f .. %.4f" % (c[c != 0].min(), c.max()))
        if "vars" in h.axes.name:
            print("  vars", list(h.axes["vars"]))
for k, h in z.items():
    if k.endswith("_minnlo_ratio"):
        c = h[{"vars": "central"}].values()[0, :, :, 0]
        print(
            "  central factor per qT bin (first |Y| row):", np.round(c[0], 3).tolist()
        )
meta = d.get("meta_data", {})
print("meta keys", list(meta.keys()) if isinstance(meta, dict) else type(meta))
cfg = (
    meta.get("scetlib_config") or meta.get("config") if isinstance(meta, dict) else None
)


def find(o, keys, path=""):
    if isinstance(o, dict):
        for k, v in o.items():
            if str(k) in keys:
                print(path + "/" + str(k), "=", v)
            find(v, keys, path + "/" + str(k))


find(
    d,
    {
        "np_model",
        "softplus_s",
        "heavy_quark_selection",
        "heavy_quark_blend_nuisances",
        "heavy_quark_mum_nuisances",
        "qed_isr",
        "lambda2",
        "lambda4",
        "lambda2_nu",
        "delta_lambda2",
        "command",
    },
)
