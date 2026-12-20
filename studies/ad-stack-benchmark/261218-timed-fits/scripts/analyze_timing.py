#!/usr/bin/env python3
"""Per-phase cost table of the L8 timed fits (261218-timed-fits).

For each variant dir <base>/<V>/ it reads
  fit_<V>_*.log         every line prefixed with its epoch (scripts/ts.py); rabbit's "[timing] <phase>: <dur> s" lines
                        END at their timestamp, so a phase window is [t - dur, t]
  perf_interval.csv     perf stat -I 10000: task-clock (CPU-ms), cycles:u, instructions:u per interval, times relative
                        to perf start (= "[bench] perf_start_epoch")
  counts.txt            one "epoch kind" line per SCETlib call (scripts/shim/sitecustomize.py)
  sampler.txt           "epoch pid cpu_s rss_GB hwm_GB threads node0free load1" every 10 s
  time_v.txt            /usr/bin/time -v totals
and writes a markdown table (stdout) + JSON (--json).

Phases: setup (perf start -> minimisation start: container, imports, card + cache load, model build, trace),
minimisation (fitter.minimize), post-fit Hessian (loss_val_grad_hess), EDM/cov (edmval_cov), impacts
(impacts_parms + global_impacts_parms), hists (save_hists), total (time -v). CPU-s, cycles and instructions per
window are differences of the cumulative perf series, linearly interpolated at the window edges (10 s resolution).
"""
import argparse
import glob
import json
import os
import re

import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument(
    "--base",
    default="/ceph/submit/data/group/cms/store/user/lavezzo/alphaS/261218_timed_fits",
)
ap.add_argument("--variants", nargs="+", default=["G1", "G2", "G3", "E1", "E0"])
ap.add_argument("--json", default=None)
args = ap.parse_args()

ANSI = re.compile(r"\x1b\[[0-9;]*m")
TIMING = {
    "minimisation": r"\[timing\] fitter\.minimize\(\): ([\d.]+) s",
    "post-fit Hessian": r"\[timing\] loss_val_grad_hess\(\) \(postfit cov\): ([\d.]+) s",
    "EDM/cov": r"\[timing\] edmval_cov\(\): ([\d.]+) s",
    "impacts (trad)": r"\[timing\] impacts_parms\(\): ([\d.]+) s",
    "impacts (global)": r"\[timing\] global_impacts_parms\(\): ([\d.]+) s",
    "hists": r"\[timing\] save_hists\(\) \(postfit, incl\. saturated tests\): ([\d.]+) s",
}


def parse_log(path):
    out = {"windows": {}, "scipy": {}}
    lines = [ANSI.sub("", l.rstrip("\n")) for l in open(path, errors="replace")]
    for l in lines:
        ep, _, rest = l.partition(" ")
        try:
            t = float(ep)
        except ValueError:
            continue
        m = re.search(r"perf_start_epoch=([\d.]+)", rest)
        if m:
            out["perf_start"] = float(m.group(1))
        m = re.search(r"perf_end_epoch=([\d.]+)", rest)
        if m:
            out["perf_end"] = float(m.group(1))
        m = re.search(r"loadavg_(start|end)=([\d.]+)", rest)
        if m:
            out["load_" + m.group(1)] = float(m.group(2))
        for ph, rx in TIMING.items():
            m = re.search(rx, rest)
            if m:
                d = float(m.group(1))
                out["windows"].setdefault(ph, []).append((t - d, t))
        m = re.match(
            r"\s*(nit|nfev|njev|nhev|cg_niter|status|fun|optimality|barrier_parameter): (\S+)",
            rest,
        )
        if m and m.group(1) not in out["scipy"]:
            out["scipy"][m.group(1)] = m.group(2)
        m = re.search(r"Iteration (\d+): loss ([\d.eE+-]+)", rest)
        if m:
            out["last_iter"] = (int(m.group(1)), float(m.group(2)))
        if "ValueError" in rest or "Traceback" in rest:
            out.setdefault("errors", []).append(rest[:200])
        m = re.search(r"\[time\]\s+Exit status: (\d+)", rest)
        if m:
            out["exit"] = int(m.group(1))
    return out


def parse_perf(path, t0):
    series = {}
    for l in open(path):
        if l.startswith("#") or not l.strip():
            continue
        f = l.strip().split(",")
        try:
            t, v = float(f[0]), float(f[1])
        except ValueError:
            continue
        ev = f[3].split(":")[0]
        series.setdefault(ev, []).append((t0 + t, v))
    cum = {}
    for ev, s in series.items():
        s = np.array(sorted(s))
        # interval counts -> cumulative; prepend (t0, 0)
        cum[ev] = (
            np.concatenate([[t0], s[:, 0]]),
            np.concatenate([[0.0], np.cumsum(s[:, 1])]),
        )
    return cum


def window_sum(cum, ev, a, b):
    t, c = cum[ev]
    return float(np.interp(b, t, c) - np.interp(a, t, c))


def parse_time_v(path):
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
            v = l.split(": ", 1)[1].split(":")
            s = 0.0
            for x in v:
                s = s * 60 + float(x)
            d["wall"] = s
    return d


def counts_in(evts, a, b):
    out = {}
    for t, k in evts:
        if a <= t <= b:
            out[k] = out.get(k, 0) + 1
    return out


res = {}
for V in args.variants:
    d = os.path.join(args.base, V)
    logs = sorted(glob.glob(os.path.join(d, f"fit_{V}_*.log")))
    if not logs:
        continue
    L = parse_log(logs[-1])
    if "perf_start" not in L:
        continue
    cum = parse_perf(os.path.join(d, "perf_interval.csv"), L["perf_start"])
    evts = []
    for l in open(os.path.join(d, "counts.txt")):
        p = l.split()
        if len(p) == 2:
            evts.append((float(p[0]), p[1]))
    samp = (
        np.loadtxt(os.path.join(d, "sampler.txt"), usecols=(0, 3))
        if os.path.exists(os.path.join(d, "sampler.txt"))
        else np.zeros((0, 2))
    )
    tv = (
        parse_time_v(os.path.join(d, "time_v.txt"))
        if os.path.exists(os.path.join(d, "time_v.txt"))
        else {}
    )
    wins = {}
    if "minimisation" in L["windows"]:
        wins["setup"] = (L["perf_start"], L["windows"]["minimisation"][0][0])
    for ph, w in L["windows"].items():
        wins[ph] = (w[0][0], w[-1][1]) if len(w) == 1 else (w[0][0], w[-1][1])
    end = L.get(
        "perf_end", max(b for a, b in wins.values()) if wins else L["perf_start"]
    )
    wins["total"] = (L["perf_start"], end)
    rows = {}
    for ph, (a, b) in wins.items():
        r = {"wall_s": b - a}
        for ev, key in (
            ("task-clock", "cpu_s"),
            ("cycles", "Gcyc"),
            ("instructions", "Ginstr"),
        ):
            if ev in cum:
                v = window_sum(cum, ev, a, b)
                r[key] = v / 1e3 if ev == "task-clock" else v / 1e9
        sel = (samp[:, 0] >= a) & (samp[:, 0] <= b) if len(samp) else []
        r["rss_max_GB"] = float(samp[sel, 1].max()) if len(samp) and sel.any() else None
        r["counts"] = counts_in(evts, a, b)
        rows[ph] = r
    res[V] = {
        "phases": rows,
        "scipy": L["scipy"],
        "time_v": tv,
        "exit": L.get("exit"),
        "errors": L.get("errors", []),
        "load_start": L.get("load_start"),
        "load_end": L.get("load_end"),
        "last_iter": L.get("last_iter"),
    }

order = [
    "setup",
    "minimisation",
    "post-fit Hessian",
    "EDM/cov",
    "impacts (trad)",
    "impacts (global)",
    "hists",
    "total",
]
print(
    "| variant | phase | wall | CPU-s | Gcycles | Ginstr | peak RSS GB | LG replays (hits) | HVP req / exec |"
)
print("|---|---|---:|---:|---:|---:|---:|---|---|")
for V, R in res.items():
    for ph in order:
        if ph not in R["phases"]:
            continue
        r = R["phases"][ph]
        c = r["counts"]
        w = r["wall_s"]
        ws = (
            f"{w/3600:.2f} h"
            if w > 5400
            else (f"{w/60:.1f} min" if w > 120 else f"{w:.1f} s")
        )
        print(
            f"| {V} | {ph} | {ws} | {r.get('cpu_s', float('nan')):,.0f} | {r.get('Gcyc', float('nan')):,.0f} | "
            f"{r.get('Ginstr', float('nan')):,.0f} | {r['rss_max_GB'] if r['rss_max_GB'] is not None else '-'} | "
            f"{c.get('lg_replay', 0)} ({c.get('lg_hit', 0)}) | {c.get('hvp_req', 0)} / {c.get('hvp_exec', 0)} |"
        )
print()
for V, R in res.items():
    tv = R["time_v"]
    print(
        f"{V}: exit {R['exit']} scipy {R['scipy']} last_iter {R['last_iter']} load {R['load_start']}->{R['load_end']} "
        f"time-v wall {tv.get('wall')} user+sys {tv.get('user', 0)+tv.get('sys', 0):.0f} maxRSS {tv.get('maxrss_kb', 0)/1048576:.1f} GB "
        f"errors {R['errors'][:1]}"
    )
if args.json:
    json.dump(res, open(args.json, "w"), indent=1)
