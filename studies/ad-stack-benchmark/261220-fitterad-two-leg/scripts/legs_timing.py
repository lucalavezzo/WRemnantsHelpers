#!/usr/bin/env python3
"""legs_timing.py <run dir> <label>: per-leg wall windows from the timestamped run log + per-process CPU-s from the 30 s
sampler (last sample of each rabbit_fit python PID: utime+stime; undercounts by <= 30 s of that process) + totals from
/usr/bin/time -v (user+sys over the whole fitterAD.sh call, exit status, max RSS)."""
import glob, re, sys

d, V = sys.argv[1], sys.argv[2]
lg = sorted(glob.glob(f"{d}/run_{V}_*.log"))[-1]
A = re.compile(r"\x1b\[[0-9;]*m")
ev = []
for l in open(lg, errors="replace"):
    l = A.sub("", l)
    p = l.split(" ", 1)
    try:
        t = float(p[0])
    except Exception:
        continue
    s = p[1] if len(p) > 1 else ""
    if s.startswith("rabbit_fit.py "):
        ev.append((t, "start", ""))
    elif "Perform iterative fit" in s:
        ev.append((t, "minimize_start", ""))
    elif "[timing]" in s:
        ev.append((t, "timing", s.split("[timing]")[1].strip()))
    elif s.startswith("[run] end"):
        ev.append((t, "end", ""))
legs, cur = [], None
for t, k, s in ev:
    if k == "start":
        cur = {"start": t, "timings": []}
        legs.append(cur)
    elif k == "minimize_start":
        cur["min_start"] = t
    elif k == "timing":
        cur["timings"].append(s)
        if s.startswith("fitter.minimize()"):
            cur["min_end"] = t
        cur["last"] = t
    elif k == "end":
        end = t
for i, L in enumerate(legs):
    L["stop"] = legs[i + 1]["start"] if i + 1 < len(legs) else end
# sampler: last CPU per pid, ordered by first appearance
cpu, first = {}, {}
for l in open(f"{d}/sampler.txt"):
    f = l.split()
    t, pid, c, rss = float(f[0]), f[1], float(f[2]), float(f[3])
    cpu[pid] = (c, max(rss, cpu.get(pid, (0, 0))[1]))
    first.setdefault(pid, t)
pids = sorted(first, key=first.get)
tv = open(f"{d}/time_v.txt").read()
g = lambda k: re.search(k + r":\s*(.*)", tv).group(1)
print(f"{V}: log {lg}")
for i, L in enumerate(legs):
    c, r = cpu[pids[i]] if i < len(pids) else (float("nan"), float("nan"))
    setup = L.get("min_start", float("nan")) - L["start"]
    mini = L.get("min_end", float("nan")) - L.get("min_start", float("nan"))
    post = L["stop"] - L.get("min_end", L["stop"])
    print(
        f"  leg {i+1}: process wall {L['stop']-L['start']:.0f} s (setup {setup:.0f}, minimize {mini:.0f}, after minimize {post:.0f}); "
        f"CPU-s (sampler) {c:.0f}; peak RSS (sampler) {r:.1f} GB"
    )
    for s in L["timings"]:
        print(f"      [timing] {s}")
W = g(r"Elapsed \(wall clock\) time \(h:mm:ss or m:ss\)")
U = float(g(r"User time \(seconds\)"))
S = float(g(r"System time \(seconds\)"))
M = int(g(r"Maximum resident set size \(kbytes\)")) / 1048576
X = g("Exit status").strip()
print(
    f"  total (time -v): wall {W}, user+sys {U + S:.0f} CPU-s (user {U:.0f}, sys {S:.0f}), max RSS {M:.1f} GB, exit status {X}"
)
