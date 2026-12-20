"""Result tables for 261217-percall-timings from the percall_bench JSONs (sequential campaign).

    table.py --runs <dir> [--tag seq] [--md out.md]

Per variant (latest run per label; the F reference runs are all listed and their mean is the ratio base):
  per call (lg, hvp = hvp_first+hvp_next, hess_1..3): median CPU-s, wall s, Gcycles, Ginstructions, effective GHz,
  peak RSS, HVPs executed/requested; ratios to F in CPU-s, Gcycles and Ginstructions;
  agreement of the saved numbers (loss, gradient, HVPs, param-model Hessian block) with the first F reference.
"""

import argparse
import glob
import json
import os

import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("--runs", required=True)
ap.add_argument("--tag", default="seq")
ap.add_argument("--md", default=None)
a = ap.parse_args()

files = sorted(glob.glob(os.path.join(a.runs, f"*_{a.tag}_*.json")))
R = [json.load(open(f)) for f in files]
out = []
P = out.append


def calls(r, kinds):
    return [x for x in r["records"] if x["kind"] in kinds and not x["warmup"]]


def med(rs, key):
    v = [x[key] for x in rs if x.get(key) is not None]
    return float(np.median(v)) if v else float("nan")


def spread(rs, key):
    v = np.array([x[key] for x in rs if x.get(key) is not None], float)
    return float((v.max() - v.min()) / np.median(v)) if v.size > 1 else float("nan")


KIND = {
    "lg": ["lg"],
    "hvp_first": ["hvp_first"],
    "hvp_next": ["hvp_next"],
    "hess_1": ["hess_1"],
    "hess_2": ["hess_2"],
    "hess_3": ["hess_3"],
}
refs = [r for r in R if r["env"]["label"] == f"F_{a.tag}"]
base = {}
for k, kinds in KIND.items():
    vals = {
        key: [med(calls(r, kinds), key) for r in refs]
        for key in ("cpu_s", "gcycles", "ginstr", "wall_s")
    }
    base[k] = {
        key: np.nanmean(v) if len(v) else float("nan") for key, v in vals.items()
    }

P(
    "| run (start) | call | n | CPU-s median (spread) | wall s | Gcycles | Ginstr | GHz eff | peak RSS GB | HVP exec/req | "
    "CPU-s / F | Gcyc / F | Ginstr / F |"
)
P("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
for r in R:
    lab = r["env"]["label"]
    for k, kinds in KIND.items():
        rs = calls(r, kinds)
        if not rs:
            continue
        c, w, g, i = (med(rs, x) for x in ("cpu_s", "wall_s", "gcycles", "ginstr"))
        hz = med(rs, "ghz_eff")
        rss = max(x["peak_rss_call_GB"] or 0 for x in rs)
        ex = int(np.median([x["hvp_exec"] for x in rs]))
        rq = int(np.median([x["hvp_req"] for x in rs]))
        b = base[k]
        P(
            f"| {lab} ({r['env']['start'][11:16]}) | {k} | {len(rs)} | {c:.0f} ({spread(rs, 'cpu_s'):.1%}) | {w:.1f} | "
            f"{g:.0f} | {i:.0f} | {hz:.2f} | {rss:.1f} | {ex}/{rq} | {c / b['cpu_s']:.3f} | {g / b['gcycles']:.3f} | "
            f"{i / b['ginstr']:.3f} |"
        )
P("")

P(
    "| run | cores | load start/end | siblings busy (mean during) | THP GB end | NUMA end (N0/N1 GB) | memctl |"
)
P("|---|---|---|---|---|---|---|")
for r in R:
    e = r["env"]
    s = e.get("sampler") or []
    sb = (
        np.mean([x["siblings_busy"] for x in s if x["siblings_busy"] is not None])
        if s
        else float("nan")
    )
    me = e.get("mem_state_end", {})
    P(
        f"| {e['label']} ({e['start'][11:16]}) | {e['cores'][0]}-{e['cores'][-1]} ({e['n_cores']}), nproc "
        f"{e['nproc_seen']} | {e['loadavg_start'][0]:.0f}/{e['loadavg_end'][0]:.0f} | {sb:.3f} | "
        f"{me.get('AnonHugePages_GB', float('nan')):.1f} | {me.get('N0_GB_4k_equiv', 0):.0f}/{me.get('N1_GB_4k_equiv', 0):.0f} | "
        f"{e.get('memctl')} |"
    )
P("")

seqs = [r for r in R if r.get("sequence")]
if refs and os.path.exists(refs[0]["numbers_npz"]):
    N0 = np.load(refs[0]["numbers_npz"])
    P(
        f"Agreement with {refs[0]['env']['label']} ({refs[0]['env']['start']}): max |diff| / max |ref| over the "
        "saved outputs of each kind (bitwise = every byte equal)\n"
    )
    groups = {
        "loss": "lg_val",
        "gradient": "lg_grad",
        "HVP": "hvp_",
        "Hessian PM block": "hess_",
    }
    P("| run | " + " | ".join(groups) + " |")
    P("|---|" + "---|" * len(groups))
    for r in R:
        if r is refs[0] or not os.path.exists(r["numbers_npz"]):
            continue
        N = np.load(r["numbers_npz"])
        cells = []
        for g, pre in groups.items():
            ks = [
                k
                for k in N0.files
                if k.startswith(pre) and k in N.files and N[k].shape == N0[k].shape
            ]
            if not ks:
                cells.append("n/a")
                continue
            if all(N[k].tobytes() == N0[k].tobytes() for k in ks):
                cells.append("bitwise")
            else:
                d = max(
                    np.max(np.abs(N[k] - N0[k])) / max(np.max(np.abs(N0[k])), 1e-300)
                    for k in ks
                )
                cells.append(f"{d:.1e}")
        P(f"| {r['env']['label']} | " + " | ".join(cells) + " |")
txt = "\n".join(out)
print(txt)
if a.md:
    open(a.md, "w").write(txt + "\n")
