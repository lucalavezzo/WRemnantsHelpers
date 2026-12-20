"""Central of the HQ correction / central of the massless production adcorrAV correction (same FranksVals NP anchor,
same MiNNLO denominator), first |Y| row [0, 0.15], per qT bin. Both are cache/MiNNLO, so the ratio is
sigma_massive(HQ cache) / sigma_massless(adcorrAV cache) at the anchor (plus code/precision differences).
"""

import sys, pickle, lz4.frame, numpy as np

hq = pickle.load(lz4.frame.open(sys.argv[1]))["Z"]
av = pickle.load(lz4.frame.open(sys.argv[2]))["Z"]
k1 = [k for k in hq if k.endswith("_minnlo_ratio")][0]
k2 = [k for k in av if k.endswith("_minnlo_ratio")][0]
h1 = hq[k1][{"vars": "central"}]
h2 = av[k2][{"vars": "central"}]
print("adcorrAV axes", [(a.name, a.size) for a in h2.axes])
print("adcorrAV meta", av.get("meta_data", {}) if False else "")
e1 = h1.axes["qT"].edges
e2 = h2.axes["qT"].edges
assert np.allclose(e1, e2), (e1, e2)
y2 = h2.axes["absY"].edges
assert y2[0] == 0 and abs(y2[1] - 0.15) < 1e-9, y2
c1 = h1.values()[0, 0, :, 0]
c2 = h2.values()[0, 0, :, 0]
r = c1 / c2
for lo, hi, x in zip(e1[:-1], e1[1:], r):
    print(f"qT [{lo:5.1f},{hi:5.1f}]  massive/massless = {x:.4f}")
