#!/usr/bin/env python3
"""minimize_cpu.py <dir:label>... : CPU-s (perf task-clock) and wall inside the minimisation window
[ '[minimize] method=' line , '[timing] fitter.minimize()' line or last Iteration line ] of each fit log.
"""
import glob, re, sys

for arg in sys.argv[1:]:
    d, lab = arg.split(":")
    log = sorted(glob.glob(f"{d}/fit_{lab}_*.log"))[-1]
    t0 = t1 = ps = None
    for line in open(log, errors="replace"):
        ep = line.split(" ", 1)[0]
        if "perf_start_epoch=" in line:
            ps = float(line.split("=")[1])
        if "[minimize] method=" in line and t0 is None:
            t0 = float(ep)
        if "Iteration" in line:
            t1 = float(ep)
        if "[timing] fitter.minimize()" in line:
            t1 = float(ep)
    cpu = 0.0
    for line in open(f"{d}/perf_interval.csv"):
        p = line.strip().split(",")
        if len(p) > 3 and p[3].startswith("task-clock"):
            t = ps + float(p[0])
            if t0 <= t - 5 <= t1:
                cpu += float(p[1]) / 1000
    print(
        f"{lab}: minimise wall {t1 - t0:.0f} s, CPU {cpu:.0f} s (perf task-clock, 10 s bins)"
    )
