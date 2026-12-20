"""Merge the 21 shards of |Y| row [0, 0.15] (bins 0-69, all 70 qT bins incl. qT [0, 0.5]) of hq_btqt_s24_261215 into
a small ROW test cache; conf = production runcard with [Grid_Y] = [0, 0.15]. Read-only on the production run dir.
"""

import json, os, re, sys, time
import scetlib_cache

RUN = "/ceph/submit/data/group/cms/store/user/lavezzo/alphaS/scetlib_ad_caches/hq_btqt_s24_261215"
OUT = "/ceph/submit/data/group/cms/store/user/lavezzo/alphaS/261216_chain_prep/rowcache"
os.makedirs(OUT, exist_ok=True)
man = json.load(open(f"{RUN}/manifest.json"))
shards = [f"{RUN}/shards/{j['name']}.npz" for j in man["jobs"] if j["hi"] <= 70]
assert (
    all(os.path.exists(s) for s in shards)
    and sum(j["hi"] - j["lo"] for j in man["jobs"] if j["hi"] <= 70) == 70
)
print(len(shards), "shards")
scetlib_cache.merge_bin_caches(shards, f"{OUT}/cache.npz")
conf = open(f"{RUN}/runcard.conf").read()
conf2 = re.sub(r"(\[Grid_Y\][^\[]*?values = )\[[^\]]*\]", r"\g<1>[0, 0.15]", conf)
assert conf2 != conf
open(f"{OUT}/cache.conf", "w").write(conf2)
