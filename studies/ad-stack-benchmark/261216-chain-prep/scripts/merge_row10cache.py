"""Merge the shards of the LAST |Y| row [2, 2.5] with qT >= 0.5 (bins 701-769, 69 bins; job0210 = qT [0, 0.5] is
still building) of hq_btqt_s24_261215 into a small test cache whose absY grid ends at the acceptance edge 2.5 (which
mz_dilepton --responseGenBinning theoryCorr requires). conf = production runcard with [Grid_Y] = [2, 2.5] and
[Grid_qT] from 0.5. Read-only on the production run dir."""

import json, os, re
import scetlib_cache

RUN = "/ceph/submit/data/group/cms/store/user/lavezzo/alphaS/scetlib_ad_caches/hq_btqt_s24_261215"
OUT = (
    "/ceph/submit/data/group/cms/store/user/lavezzo/alphaS/261216_chain_prep/row10cache"
)
os.makedirs(OUT, exist_ok=True)
man = json.load(open(f"{RUN}/manifest.json"))
jobs = [j for j in man["jobs"] if j["lo"] >= 701]
assert sum(j["hi"] - j["lo"] for j in jobs) == 69
shards = [f"{RUN}/shards/{j['name']}.npz" for j in jobs]
assert all(os.path.exists(s) for s in shards)
scetlib_cache.merge_bin_caches(shards, f"{OUT}/cache.npz")
conf = open(f"{RUN}/runcard.conf").read()
conf = re.sub(r"(\[Grid_Y\][^\[]*?values = )\[[^\]]*\]", r"\g<1>[2, 2.5]", conf)
conf2 = re.sub(r"(\[Grid_qT\][^\[]*?values = \[)0, 0\.5,", r"\g<1>0.5,", conf)
assert conf2 != conf
open(f"{OUT}/cache.conf", "w").write(conf2)
