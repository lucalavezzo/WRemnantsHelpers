#!/usr/bin/env python3
"""analyze_sat.py: per-phase cost of the L8b saturated-step runs (S0, S1) from their timestamped logs.

Inputs per run dir <base>/<R>/: fit_<R>_*.log (epoch-prefixed lines, 261218-timed-fits/scripts/ts.py), perf_interval.csv
(perf stat -I 10 s: task-clock CPU-ms, cycles:u, instructions:u), counts.txt (one "epoch kind" per SCETlib call, shim),
sampler.txt ("epoch pid cpu_s rss_GB hwm_GB load1" every 10 s), time_v.txt.
Phases (log markers, in order):
  setup          perf start -> "Save data histogram" (container, imports, card + cache load, model build)
  pre-subfit     -> "trust-constr warm start": full saturated test at the loaded point + ptll hists with errors
                    (one dense Hessian at the main minimum)
  precond        -> "trust-constr start loss": preconditioner reference Hessian + spectral whitening
  sub-fit        -> "Wrote parameter snapshot (converged)": the projected-saturated minimisation
  post-subfit    -> "[timing] save_hists": EDM at the sub-fit minimum (dense Hessian) + chi2 printout
  write/exit     -> perf end
Writes a markdown table to stdout and JSON (--json)."""
import argparse, glob, json, os, re
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument(
    "--base",
    default="/ceph/submit/data/group/cms/store/user/lavezzo/alphaS/261219_saturated_subfit",
)
ap.add_argument("--runs", nargs="+", default=["S1", "S0"])
ap.add_argument("--json", default=None)
args = ap.parse_args()
ANSI = re.compile(r"\x1b\[[0-9;]*m")
MARK = [
    ("setup", "Save data histogram for Project"),
    ("pre-subfit", "trust-constr warm start"),
    ("precond", "trust-constr start loss"),
    ("sub-fit", "Wrote parameter snapshot (converged)"),
    ("post-subfit", "[timing] save_hists"),
]


def tv(path):
    d = {}
    for l in open(path):
        l = l.strip()
        for k, key in (
            ("User time (seconds)", "user"),
            ("System time (seconds)", "sys"),
            ("Maximum resident set size (kbytes)", "maxrss_kb"),
            ("Exit status", "exit"),
        ):
            if l.startswith(k):
                d[key] = float(l.split(":")[-1])
        if l.startswith("Elapsed (wall clock) time"):
            s = 0.0
            for x in l.split(": ", 1)[1].split(":"):
                s = s * 60 + float(x)
            d["wall"] = s
    return d


res = {}
for R in args.runs:
    d = f"{args.base}/{R}"
    logs = sorted(glob.glob(f"{d}/fit_{R}_*.log"))
    if not logs:
        continue
    lines = [ANSI.sub("", l.rstrip("\n")) for l in open(logs[-1], errors="replace")]
    ps = pe = None
    marks = {}
    it = []
    sat = {}
    scipy = {}
    satblock = None
    for l in lines:
        ep, _, rest = l.partition(" ")
        try:
            t = float(ep)
        except ValueError:
            continue
        if "perf_start_epoch=" in rest:
            ps = float(rest.split("perf_start_epoch=")[1].split()[0])
        if "perf_end_epoch=" in rest:
            pe = float(rest.split("perf_end_epoch=")[1].split()[0])
        for ph, m in MARK:
            if m in rest and ph not in marks:
                marks[ph] = t
        m = re.search(r"Iteration (\d+): loss ([\d.eE+-]+)", rest)
        if m:
            it.append((t, int(m.group(1)), float(m.group(2))))
        if "Saturated chi2:" in rest:
            satblock = {}
            sat.setdefault("blocks", []).append(satblock)
        if satblock is not None:
            for k, rx in (
                ("ndof", r"ndof: (\d+)"),
                ("2dNLL", r"2\*deltaNLL: ([\d.]+)"),
                ("p", r"p-value: ([\d.]+)%"),
            ):
                m = re.search(rx, rest)
                if m and k not in satblock:
                    satblock[k] = float(m.group(1))
            if "p" in satblock:
                satblock = None
        m = re.search(r"edmval: (\S+)", rest)
        if m:
            sat["edm"] = float(m.group(1))
        m = re.match(
            r"\s*(nit|nfev|njev|nhev|cg_niter|status|fun|optimality|barrier_parameter|message): (.+)",
            rest,
        )
        if m and "precond" in marks and m.group(1) not in scipy:
            scipy[m.group(1)] = m.group(2).strip()
    # perf cumulative
    ser = {}
    for l in open(f"{d}/perf_interval.csv"):
        f = l.strip().split(",")
        if len(f) < 4 or l.startswith("#"):
            continue
        try:
            ser.setdefault(f[3].split(":")[0], []).append(
                (ps + float(f[0]), float(f[1]))
            )
        except ValueError:
            pass
    cum = {
        k: (np.r_[ps, np.array(v)[:, 0]], np.r_[0, np.cumsum(np.array(v)[:, 1])])
        for k, v in ser.items()
    }
    ws = lambda ev, a, b: float(np.interp(b, *cum[ev]) - np.interp(a, *cum[ev]))
    ev = [
        (float(x.split()[0]), x.split()[1])
        for x in open(f"{d}/counts.txt")
        if len(x.split()) == 2
    ]
    samp = (
        np.loadtxt(f"{d}/sampler.txt", usecols=(0, 4))
        if os.path.exists(f"{d}/sampler.txt")
        else np.zeros((0, 2))
    )
    edges = (
        [("setup", ps)] + [(ph, marks.get(ph)) for ph, _ in MARK] + [("write/exit", pe)]
    )
    rows = {}
    prev = ps
    for ph, t in edges[1:]:
        if t is None:
            continue
        a, b = prev, t
        prev = t
        r = {
            "wall_s": b - a,
            "cpu_s": ws("task-clock", a, b) / 1e3,
            "Ginstr": ws("instructions", a, b) / 1e9,
        }
        sel = (samp[:, 0] >= a) & (samp[:, 0] <= b) if len(samp) else np.zeros(0, bool)
        r["hwm_GB"] = float(samp[sel, 1].max()) if sel.any() else None
        c = {}
        for te, k in ev:
            if a <= te <= b:
                c[k] = c.get(k, 0) + 1
        r["counts"] = c
        rows[ph] = r
    a, b = ps, pe
    rows["total"] = {
        "wall_s": b - a,
        "cpu_s": ws("task-clock", a, b) / 1e3,
        "Ginstr": ws("instructions", a, b) / 1e9,
        "hwm_GB": float(samp[:, 1].max()) if len(samp) else None,
        "counts": {k: sum(1 for _, kk in ev if kk == k) for k in set(k for _, k in ev)},
    }
    # iteration series with cumulative CPU from sub-fit start
    t0 = marks.get("precond")
    its = [(i, (t - t0), ws("task-clock", t0, t) / 1e3, L) for t, i, L in it]
    res[R] = {
        "phases": rows,
        "sat": sat,
        "scipy": scipy,
        "time_v": tv(f"{d}/time_v.txt"),
        "iters": its,
        "subfit_start": t0,
    }

fmt = lambda w: (
    f"{w/3600:.2f} h" if w > 5400 else (f"{w/60:.1f} min" if w > 120 else f"{w:.1f} s")
)
print(
    "| run | phase | wall | CPU-s | Ginstr | peak RSS GB | LG replay (hit) | HVP req / exec |"
)
print("|---|---|---:|---:|---:|---:|---:|---:|")
for R, X in res.items():
    for ph, r in X["phases"].items():
        c = r["counts"]
        h = "-" if r["hwm_GB"] is None else f"{r['hwm_GB']:.0f}"
        print(
            f"| {R} | {ph} | {fmt(r['wall_s'])} | {r['cpu_s']:,.0f} | {r['Ginstr']:,.0f} | "
            f"{h} | {c.get('lg_replay',0)} ({c.get('lg_hit',0)}) | "
            f"{c.get('hvp_req',0)} / {c.get('hvp_exec',0)} |"
        )
print()
for R, X in res.items():
    t = X["time_v"]
    print(
        f"{R}: time-v exit {t.get('exit')} wall {t.get('wall')} s user+sys {t.get('user',0)+t.get('sys',0):,.0f} "
        f"maxRSS {t.get('maxrss_kb',0)/1048576:.1f} GB | scipy {X['scipy']} | sat {X['sat']}"
    )
if args.json:
    json.dump(res, open(args.json, "w"), indent=1)
