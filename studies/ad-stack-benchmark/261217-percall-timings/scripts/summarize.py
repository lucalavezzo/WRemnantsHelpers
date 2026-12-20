"""Summary table (markdown) of percall_bench.py runs, plus a cross-variant agreement check.

    summarize.py run1.json [run2.json ...] [--ref run1.json] [--md out.md]

Per run: conditions (cores, threads, nproc seen, load at start/end, busy fraction of the run's
cores and of their HT siblings at start / mean during / end), per-call medians with min-max,
CPU-seconds, CPU/wall, peak RSS, HVPs executed/requested per call; the scripted sequence's
HVP counts. The agreement check compares each run's first measured outputs (loss, gradient,
HVPs, the param-model block of the dense Hessian) with the reference run's: same seed, same
points, so a bitwise-identical variant shows max|diff| = 0.
"""

import argparse
import json
import os

import numpy as np

ap = argparse.ArgumentParser(description=__doc__)
ap.add_argument("runs", nargs="+")
ap.add_argument(
    "--ref", default=None, help="reference run for the agreement check (default: first)"
)
ap.add_argument("--md", default=None, help="also write the markdown here")
a = ap.parse_args()

R = [json.load(open(p)) for p in a.runs]
out = []
P = out.append

dbg = [r["env"]["label"] for r in R if r["env"].get("debug")]
if dbg:
    P(f"**DEBUG runs (not benchmark results): {', '.join(dbg)}**\n")

P(
    "| run | cores (n) | threads | nproc | load start / end | busy cores / siblings: start, during, end | peak RSS GB |"
)
P("|---|---|---|---|---|---|---|")
for r in R:
    e = r["env"]
    s = e.get("sampler") or []
    dur_c = (
        np.mean([x["cores_busy"] for x in s if x["cores_busy"] is not None])
        if s
        else float("nan")
    )
    dur_s = (
        np.mean([x["siblings_busy"] for x in s if x["siblings_busy"] is not None])
        if s
        else float("nan")
    )
    cl = e["cores"]
    P(
        f"| {e['label']} | {cl[0]}-{cl[-1]} ({e['n_cores']}) | {e['threads']} | {e['nproc_seen']} | "
        f"{e['loadavg_start'][0]:.0f} / {e['loadavg_end'][0]:.0f} | "
        f"{e['busy_start']['cores']['mean']:.2f}/{e['busy_start']['siblings']['mean']:.2f}, "
        f"{dur_c:.2f}/{dur_s:.2f}, {e['busy_end']['cores']['mean']:.2f}/{e['busy_end']['siblings']['mean']:.2f} | "
        f"{e['peak_rss_process_GB']:.2f} |"
    )
P("")

order = ["setup", "lg", "hvp_first", "hvp_next", "hess_1", "hess_2", "hess_3"]
P(
    "| run | call | n | wall s median [min, max] | CPU s median | CPU/wall | peak RSS GB (call) | HVP exec/req per call | LG replays per call |"
)
P("|---|---|---|---|---|---|---|---|---|")
for r in R:
    S = r["summary"]
    for k in order + sorted(set(S) - set(order)):
        if k not in S:
            continue
        s = S[k]
        w, c, cw = s["wall_s"], s["cpu_s"], s["cpu_per_wall"]
        P(
            f"| {r['env']['label']} | {k} | {w['n']} | {w['median']:.3f} [{w['min']:.3f}, {w['max']:.3f}] | "
            f"{c['median']:.1f} | {cw['median'] if cw else float('nan'):.1f} | {s['peak_rss_call_GB']:.2f} | "
            f"{s['hvp_exec_per_call']['median']:.0f}/{s['hvp_req_per_call']['median']:.0f} | "
            f"{s['lg_replays_per_call']['median']:.0f} |"
        )
P("")

seqs = [r for r in R if r.get("sequence")]
if seqs:
    P(
        "| run | sequence (iters x CG, reject every, post-fit Hessians) | hessp calls | HVPs requested | HVPs executed | exec/req | LG calls / replays | wall s | CPU s |"
    )
    P("|---|---|---|---|---|---|---|---|---|")
    for r in seqs:
        q = r["sequence"]
        P(
            f"| {r['env']['label']} | {q['iters']} x {q['cg']}, {q['reject_every']}, {q['post_fit_hessians']} | "
            f"{q['hessp_calls']} | {q['hvp_req']} | {q['hvp_exec']} | "
            f"{q['hvp_exec'] / q['hvp_req'] if q['hvp_req'] else float('nan'):.3f} | "
            f"{q['lg_calls']} / {q['lg_replays']} | {q['wall_s']:.1f} | {q['cpu_s']:.1f} |"
        )
    P("")

ref = json.load(open(a.ref)) if a.ref else R[0]
try:
    N0 = np.load(ref["numbers_npz"])
    P(
        f"Agreement with {ref['env']['label']} (same seed and points; max |diff| / max |ref| per output):\n"
    )
    P("| run | " + " | ".join(sorted(N0.files)) + " |")
    P("|---|" + "---|" * len(N0.files))
    for r in R:
        if r is ref or not os.path.exists(r["numbers_npz"]):
            continue
        N = np.load(r["numbers_npz"])
        cells = []
        for k in sorted(N0.files):
            if k not in N.files or N[k].shape != N0[k].shape:
                cells.append("n/a")
                continue
            d = np.max(np.abs(N[k] - N0[k])) / max(np.max(np.abs(N0[k])), 1e-300)
            cells.append("bitwise" if N[k].tobytes() == N0[k].tobytes() else f"{d:.1e}")
        P(f"| {r['env']['label']} | " + " | ".join(cells) + " |")
except (OSError, KeyError) as e:
    P(f"(agreement check skipped: {e})")

txt = "\n".join(out)
print(txt)
if a.md:
    with open(a.md, "w") as f:
        f.write(txt + "\n")
