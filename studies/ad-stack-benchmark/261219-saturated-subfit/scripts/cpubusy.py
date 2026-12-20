#!/usr/bin/env python3
"""cpubusy.py <stat_a> <stat_b> : average busy fraction between two /proc/stat snapshots for cores 0-127 (ours),
their HT siblings 384-511, the rest of NUMA node 0 (128-191, 512-575) and node 1 (192-383, 576-767).
"""
import sys


def rd(p):
    d = {}
    for l in open(p):
        if l.startswith("cpu") and l[3].isdigit():
            f = l.split()
            v = list(map(int, f[1:9]))
            d[int(f[0][3:])] = (sum(v) - v[3] - v[4], sum(v))
    return d


a, b = rd(sys.argv[1]), rd(sys.argv[2])


def busy(cs):
    bu = sum(b[c][0] - a[c][0] for c in cs)
    to = sum(b[c][1] - a[c][1] for c in cs)
    return bu / to if to else float("nan")


G = {
    "ours_0-127": range(0, 128),
    "siblings_384-511": range(384, 512),
    "node0_rest": list(range(128, 192)) + list(range(512, 576)),
    "node1": list(range(192, 384)) + list(range(576, 768)),
}
print(" ".join(f"{k}={busy(v)*100:.1f}%" for k, v in G.items()))
