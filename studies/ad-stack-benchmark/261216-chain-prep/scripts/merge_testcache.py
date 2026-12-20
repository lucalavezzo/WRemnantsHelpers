"""Merge every present shard of hq_btqt_s24_261215 with qT >= 0.5 GeV (all but job0000) into a TEST cache.

The 10 missing shards are all qT [0, 0.5] bins (|Y| rows 1-10), so dropping row 0's qT [0, 0.5] too gives a
rectangular 11 |Y| x 69 qT = 759-bin grid; the test .conf is the production runcard with [Grid_qT] starting at 0.5.
Read-only on the production run dir. Output in our own ceph area.
"""

import json, os, re, sys, time
import scetlib_cache

RUN = "/ceph/submit/data/group/cms/store/user/lavezzo/alphaS/scetlib_ad_caches/hq_btqt_s24_261215"
OUT = (
    "/ceph/submit/data/group/cms/store/user/lavezzo/alphaS/261216_chain_prep/testcache"
)
man = json.load(open(f"{RUN}/manifest.json"))
shards = []
for j in man["jobs"]:
    p = f"{RUN}/shards/{j['name']}.npz"
    qlo = man["bins"][j["lo"]][4]
    if qlo < 0.5:
        continue
    if not os.path.exists(p):
        sys.exit(f"missing qT>=0.5 shard {p}")
    shards.append(p)
print(len(shards), "shards")
t0 = time.time()
scetlib_cache.merge_bin_caches(shards, f"{OUT}/cache.npz")
print(f"merged in {time.time()-t0:.1f} s")
conf = open(f"{RUN}/runcard.conf").read()
conf2 = re.sub(r"(\[Grid_qT\][^\[]*?values = \[)0, 0\.5,", r"\g<1>0.5,", conf)
assert conf2 != conf
open(f"{OUT}/cache.conf", "w").write(conf2)
print("wrote", f"{OUT}/cache.conf")
