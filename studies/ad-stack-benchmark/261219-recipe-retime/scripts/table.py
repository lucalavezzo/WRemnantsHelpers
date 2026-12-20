#!/usr/bin/env python3
"""table.py: per-leg and per-recipe table (markdown) for 261219-recipe-retime. Leg = 'Perform iterative fit' -> last
iteration (minimisation incl. the preconditioner's reference Hessian; excludes setup/cache load, listed separately as
process wall from time -v minus leg). CPU-s, Gcycles, Ginstr from perf stat -I 10 s over the leg window. Also the wall /
CPU at which loss - E1min first drops to <= 1e-4 along the chained recipe."""
import glob, json, sys

C = "/ceph/submit/data/group/cms/store/user/lavezzo/alphaS/261219_recipe_retime"
L = "/home/submit/lavezzo/alphaS/WRemnantsHelpers/studies/ad-stack-benchmark/261219-recipe-retime/logs"
EMIN = 367.1377217728
A = {}
for f in glob.glob(f"{L}/analyze_*.json"):
    A.update(json.load(open(f)))


def leg(r):
    d = f"{C}/{r}"
    log = sorted(glob.glob(f"{d}/fit_{r}_*.log"))[-1]
    ps = ta = t1 = None
    its = []
    for line in open(log, errors="replace"):
        ep = line.split(" ", 1)[0]
        if "perf_start_epoch=" in line:
            ps = float(line.split("=")[1])
        if "Perform iterative fit" in line and ta is None:
            ta = float(ep)
        if "callbacks.py: Iteration" in line:
            t1 = float(ep)
            its.append((t1, float(line.split("loss ")[1].split()[0]) - EMIN))
        if "minimizer status" in line:
            t1 = float(ep)
    rows = []
    for line in open(f"{d}/perf_interval.csv"):
        p = line.strip().split(",")
        if len(p) > 3:
            rows.append((ps + float(p[0]), p[3].split(":")[0], float(p[1])))
    s = lambda ev, a, b: sum(v for t, e, v in rows if e == ev and a <= t - 5 <= b)
    cpu_at = lambda t: s("task-clock", ta, t) / 1000
    return dict(
        wall=t1 - ta,
        cpu=cpu_at(t1),
        gcyc=s("cycles", ta, t1) / 1e9,
        ginstr=s("instructions", ta, t1) / 1e9,
        its=its,
        ta=ta,
        cpu_at=cpu_at,
    )


rows = []
print(
    "| run | leg | iterations | wall [s] | CPU-s | Gcycles | Ginstr | executed HVPs / LG replays | setup wall [s] | peak RSS [GB] | end Δloss | max \\|Δx\\|/σ (param) | Δα_s/σ | exit | termination |"
)
print("|---|---|---:|---:|---:|---:|---:|---|---:|---:|---:|---|---:|---|---|")
tot = {}
for R, legs in [
    ("R100", ["R100g", "R100x"]),
    ("R150", ["R150g", "R150x"]),
    ("R200", ["R200g", "R200x"]),
    ("X40", ["X40c", "X40x"]),
]:
    T = dict(wall=0, cpu=0, gcyc=0, ginstr=0, it=0, hvp=0, setup=0)
    hit = None
    for r in legs:
        a = A[r]
        g = leg(r)
        c = a["counts"]
        kind = (
            "exact precond (warm)"
            if r.endswith("x")
            else ("GN cold" if r.startswith("R") else "exact cold")
        )
        setup = a["wall_s"] - g["wall"]
        hv = c.get("hvp_exec", 0)
        msg = "gtol" if "gtol" in a["message"] else "maxiter"
        print(
            f"| {R} | {kind} | {a['iterations']} | {g['wall']:.0f} | {g['cpu']/1e3:.1f}k | {g['gcyc']:.0f} | {g['ginstr']:.0f} | {hv} / {c.get('lg_replay',0)} | {setup:.0f} | {a['maxrss_gb']:.1f} | {a['dloss_vs_E1']:+.2e} | {a['max_abs_dx_over_sigma']:.2g} ({a['max_dx_param']}) | {a['alphaS_dx_over_sigma']:+.2g} | {a['exit']} | {msg} |"
        )
        if hit is None:
            for t, dl in g["its"]:
                if dl <= 1e-4:
                    hit = (T["wall"] + t - g["ta"], T["cpu"] + g["cpu_at"](t))
                    break
        T["wall"] += g["wall"]
        T["cpu"] += g["cpu"]
        T["gcyc"] += g["gcyc"]
        T["ginstr"] += g["ginstr"]
        T["it"] += a["iterations"]
        T["hvp"] += hv
        T["setup"] += setup
    T["hit"] = hit
    tot[R] = T
print(
    "\n| recipe | iterations (leg1 + leg2) | wall [s] | CPU-s | executed HVPs | to Δloss ≤ 1e-4: wall / CPU-s | vs E1 wall | vs E1 CPU-s |"
)
print("|---|---:|---:|---:|---:|---|---:|---:|")
E1w, E1c = 13875, 1.757e6
for R, T in tot.items():
    print(
        f"| {R} | {T['it']} | {T['wall']:.0f} | {T['cpu']/1e6:.3f}M | {T['hvp']} | {T['hit'][0]:.0f} s / {T['hit'][1]/1e6:.3f}M | {T['wall']/E1w:.3f} | {T['cpu']/E1c:.3f} |"
    )
print(
    f"| E1 (ref, 261218-timed-fits) | 151 | 13875 | 1.757M | 1976 | ~12000 s / 1.56M (it 138) | 1 | 1 |"
)
print(f"| E0 (ref, F build) | 112 | 49932 (13.87 h) | 6.355M | 1902 | | 3.60 | 3.62 |")
