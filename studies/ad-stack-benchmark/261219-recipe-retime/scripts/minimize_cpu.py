#!/usr/bin/env python3
"""minimize_cpu.py <dir:label>... : CPU-s (perf task-clock, 10 s bins) and wall of
 (a) the whole leg = 'Perform iterative fit' -> last Iteration / minimizer status line (includes the preconditioner
     reference Hessian, if any), and (b) minimise only = '[minimize] method=' -> same end.
Adapted from 261219-gn-convergence/scripts/minimize_cpu.py (which measures (b))."""
import glob, sys

for arg in sys.argv[1:]:
    d, lab = arg.split(":")
    log = sorted(glob.glob(f"{d}/fit_{lab}_*.log"))[-1]
    ta = tb = t1 = ps = None
    for line in open(log, errors="replace"):
        ep = line.split(" ", 1)[0]
        if "perf_start_epoch=" in line:
            ps = float(line.split("=")[1])
        if "Perform iterative fit" in line and ta is None:
            ta = float(ep)
        if "[minimize] method=" in line and tb is None:
            tb = float(ep)
        if "Iteration" in line or "minimizer status" in line:
            t1 = float(ep)
    rows = []
    for line in open(f"{d}/perf_interval.csv"):
        p = line.strip().split(",")
        if len(p) > 3 and p[3].startswith("task-clock"):
            rows.append((ps + float(p[0]), float(p[1]) / 1000))
    cpu = lambda t0: sum(c for t, c in rows if t0 <= t - 5 <= t1)
    print(
        f"{lab}: leg wall {t1 - ta:.0f} s CPU {cpu(ta):.0f} s | minimise-only wall {t1 - tb:.0f} s CPU {cpu(tb):.0f} s"
        f" | ref-Hessian wall {tb - ta:.0f} s CPU {cpu(ta) - cpu(tb):.0f} s"
    )
