#!/usr/bin/env python3
"""Merged-cache side of the qualification (task ad-stack-benchmark/261217-cache-qualify).
Loads hq_btqt_s24_261215 through WRemnants' ScetlibADXsec (the path the fits use), evaluates it at
the points of live_ref.py on all 770 bins, runs internal finite-difference checks on all bins, a
fingerprint-refusal test, and compares with the live legs on the reference bins.
   cache_check.py --cache <npz> --card <conf> --live-dir <dir> --out <json> [--threads N] [--suffix S]
"""
import argparse, configparser, json, os, sys, tempfile, time
import numpy as np
from wremnants.postprocessing.scetlib_ad.xsec_backend import ScetlibADXsec

ap = argparse.ArgumentParser()
ap.add_argument("--cache", required=True)
ap.add_argument("--card", required=True)
ap.add_argument("--live-dir", required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--threads", type=int, default=8)
ap.add_argument("--suffix", default="")
ap.add_argument("--no-refusal", action="store_true")
ap.add_argument("--fd-steps", default="1e-2,1e-3,1e-4", help="internal FD step ladder")
ap.add_argument(
    "--wait-legs", type=float, default=0, help="seconds to wait for the fresh live legs"
)
a = ap.parse_args()


def mem():
    for l in open("/proc/self/status"):
        if l.startswith("VmHWM"):
            return int(l.split()[1]) / 2**20


R = {"cache": a.cache, "card": a.card}
t0 = time.time()
x = ScetlibADXsec(a.card, a.cache, threads=a.threads)
R["load_s"] = time.time() - t0
names = x.param_names
ix = names.index
A = x.anchor.copy()
B = x.bins
R["n_bins"], R["n_params"] = int(x.n_bins), int(x.n_params)
print(f'LOAD {R["load_s"]:.0f} s, peak {mem():.1f} GiB', flush=True)

live = {}


def load_live(wait_s=0):
    t = time.time()
    import glob

    extra = (
        []
        if a.suffix
        else sorted(
            os.path.basename(f)[5:-4]
            for f in glob.glob(os.path.join(a.live_dir, "live_hq_*.npz"))
        )
    )
    for leg in ["anchor", "pdf1", "pdf57", "as120", "hqcfg"] + extra:
        f = os.path.join(
            a.live_dir,
            f"live_{leg}.npz" if leg.startswith("hq_") else f"live_{leg}{a.suffix}.npz",
        )
        while not os.path.exists(f) and time.time() - t < wait_s:
            time.sleep(60)
        if os.path.exists(f):
            for _ in range(10):  # a leg may still be writing its file
                try:
                    live[leg] = dict(np.load(f, allow_pickle=False))
                    break
                except Exception:  # noqa: BLE001
                    time.sleep(30)
            assert [str(n) for n in live[leg]["names"]] == names and np.array_equal(
                live[leg]["anchor"], A
            )
    print("live legs available:", list(live), flush=True)


load_live()
L0 = live["anchor"]
idx = []
for b in L0["bins"]:
    m = np.where(np.all(np.abs(B - b) < 1e-9, axis=1))[0]
    assert len(m) == 1, b
    idx.append(int(m[0]))
R["ref_bins"] = L0["bins"].tolist()
R["ref_idx"] = idx


def P(**kw):
    p = A.copy()
    for n, v in kw.items():
        p[ix(n)] = v
    return p


pts = {
    "A": A,
    "K": L0["point_K"],
    "W": L0["point_W"],
    "pdf1": P(pdf_eig0=1.0),
    "pdf57": P(pdf_eig28=1.0),
    "as120": P(alphas=0.120),
    "pdf1m": P(pdf_eig0=-1.0),
    "pdf57m": P(pdf_eig28=-1.0),
}
pD = L0["point_K"].copy()
pD[ix("alphas")] += 0.001
for i, c in enumerate((0.5, -0.7, 0.3, -0.4, 0.6)):
    pD[ix(f"pdf_eig{i}")] = c
pD[ix("scale_kappa_F")] = 1.3
pD[ix("pdf_eig28")] = -0.8
pts["D"] = pD
ev = {}
for k, p in pts.items():
    t1 = time.time()
    v, J = (np.asarray(z, float) for z in x.values_and_jacobian(p))
    ev[k] = (v, J)
    R[f"finite_{k}"] = bool(np.isfinite(v).all() and np.isfinite(J).all())
    R[f"nonpositive_{k}"] = int((v <= 0).sum())
    print(
        f'EVAL {k} {time.time() - t1:.0f} s finite {R[f"finite_{k}"]} nonpos {R[f"nonpositive_{k}"]}',
        flush=True,
    )
np.savez(
    os.path.splitext(a.out)[0] + "_evals.npz",
    bins=B,
    names=np.array(names),
    **{f"{k}_v": v for k, (v, J) in ev.items()},
    **{f"{k}_J": J for k, (v, J) in ev.items()},
    **{f"point_{k}": p for k, p in pts.items()},
)
R["D_over_A_range"] = [
    float((ev["D"][0] / ev["A"][0] - 1).min()),
    float((ev["D"][0] / ev["A"][0] - 1).max()),
]

# ---------------- cache vs live on the reference bins ----------------
load_live(wait_s=a.wait_legs)
NOTCOMP = (
    "alphas",
    "scale_x1",
    "scale_x2",
    "scale_x3",
    "scale_kappa_F",
)  # cache route != live AD route


def colcmp(Jc, vc, Jl, vl):
    out = {}
    for j, n in enumerate(names):
        if n.startswith("pdf_eig") or not np.isfinite(Jl[:, j]).all():
            continue
        dl, dc = Jl[:, j] / vl, Jc[:, j] / vc
        out[n] = dict(
            size=float(np.max(np.abs(dl))),
            maxdiff=float(np.max(np.abs(dc - dl))),
            worst_bin=int(np.argmax(np.abs(dc - dl))),
            comparable=n not in NOTCOMP,
        )
    return out


cmp = {}
legs = [
    ("frozen_A", L0["v"], L0["J"], "A"),
    ("frozen_K", L0["K_v"], L0["K_J"], "K"),
    ("frozen_W", L0["W_v"], L0["W_J"], "W"),
]
for leg in live:
    if leg == "anchor":
        continue
    if not np.isfinite(live[leg]["v"]).all():
        R[f"live_{leg}_nonfinite"] = live[leg]["v"].tolist()
        print(
            f'!! live leg {leg} has non-finite values {live[leg]["v"]}: not compared',
            flush=True,
        )
        continue
    ptk = "leg_" + leg
    if ptk not in ev:
        ev[ptk] = tuple(
            np.asarray(z, float) for z in x.values_and_jacobian(live[leg]["point"])
        )
        pts[ptk] = live[leg]["point"]
    legs.append((f"fresh_{leg}", live[leg]["v"], live[leg]["J"], ptk))
for leg, vl, Jl, ptk in legs:
    ii = [
        int(np.where(np.all(np.abs(B - b) < 1e-9, axis=1))[0][0])
        for b in (
            live[leg.split("_", 1)[1]]["bins"]
            if leg.startswith("fresh_")
            else L0["bins"]
        )
    ]
    vc, Jc = ev[ptk][0][ii], ev[ptk][1][ii]
    e = {
        "bins": [B[i].tolist() for i in ii],
        "point": ptk,
        "value_rel": (vc / vl - 1.0).tolist(),
        "cols": colcmp(Jc, vc, Jl, vl),
    }
    if ptk != "A":  # response relative to the anchor, both sides
        if leg.startswith("frozen_"):
            e["ratio_rel"] = ((vc / ev["A"][0][ii]) / (vl / L0["v"]) - 1.0).tolist()
    if ptk in ("leg_pdf1", "leg_pdf57"):
        e["value_rel_signflip"] = (ev[ptk[4:] + "m"][0][ii] / vl - 1.0).tolist()
    comp = {n: c for n, c in e["cols"].items() if c["comparable"]}
    e["max_value_rel"] = float(np.max(np.abs(e["value_rel"])))
    e["max_col_diff"] = max((c["maxdiff"], n) for n, c in comp.items())
    e["max_col_diff_over_size"] = max(
        [
            (c["maxdiff"] / max(c["size"], 1e-300), n)
            for n, c in comp.items()
            if c["size"] > 1e-6
        ]
        or [(np.nan, "")]
    )
    cmp[leg] = e
    print(
        f"== {leg} @ {ptk}: value rel "
        + " ".join(f"{z:+.1e}" for z in e["value_rel"])
        + (
            ("  | ratio " + " ".join(f"{z:+.1e}" for z in e["ratio_rel"]))
            if "ratio_rel" in e
            else ""
        ),
        flush=True,
    )
    print(
        f'   max comparable column diff {e["max_col_diff"][0]:.2e} dlnsig ({e["max_col_diff"][1]}), '
        f'max diff/size {e["max_col_diff_over_size"][0]:.2e} ({e["max_col_diff_over_size"][1]})',
        flush=True,
    )
    for n in (
        "hq_blend",
        "hq_blend_c",
        "hq_mum_b",
        "hq_mum_c",
        "hq_tnp_cs_b",
        "hq_tnp_primary2_c",
        "np_eff_lambda2",
        "np_gnu_lambda2",
        "tnp_gamma_nu",
        "scale_kappa_R",
        "alphas",
        "scale_kappa_F",
    ):
        c = e["cols"][n]
        print(
            f'     {n:18s} size {c["size"]:.2e}  max|cache-live| {c["maxdiff"]:.2e} dlnsig  bin {c["worst_bin"]}'
            + ("" if c["comparable"] else "  (not comparable by construction)"),
            flush=True,
        )
R["cmp"] = cmp
json.dump(R, open(a.out, "w"), indent=1, default=str)

# ---------------- HVPs: cache vs live FD of the frozen live Jacobian ----------------
hv = {}
vA = L0["v"]
for key in [k for k in L0 if k.startswith("fdhvp_")]:
    dn = key[len("fdhvp_") :]
    d = L0[f"dir_{dn}"]
    Hc = np.asarray(x.tf_fn.hvp(A, d), float)[idx]
    Hl = L0[key]
    ok = np.isfinite(Hl).all(axis=0)
    ok &= np.array([not n.startswith("pdf_eig") for n in names])
    rel = np.abs(Hc - Hl)[:, ok] / vA[:, None]
    size = np.abs(Hl)[:, ok] / vA[:, None]
    nm = [n for n, o in zip(names, ok) if o]
    comp = np.array([n not in NOTCOMP for n in nm])
    j = np.unravel_index(np.argmax(np.where(comp[None, :], rel, 0)), rel.shape)
    # slope: cache J.d vs live FD slope of the value
    sl_c = (ev["A"][1][idx] @ d) / vA
    sl_l = L0[f"fdslope_{dn}"] / vA
    hv[dn] = dict(
        max_abs_dlnsig=float(rel[:, comp].max()),
        size_dlnsig=float(size[:, comp].max()),
        worst=(int(j[0]), nm[j[1]]),
        max_rel_to_size=float(rel[:, comp].max() / max(size[:, comp].max(), 1e-300)),
        slope_max_abs_dlnsig=float(np.max(np.abs(sl_c - sl_l))),
        slope_size=float(np.max(np.abs(sl_l))),
        noncomparable_cols_max=float(rel[:, ~comp].max()) if (~comp).any() else None,
    )
    print(
        f'HVP {dn:15s}: max|cache-liveFD| {hv[dn]["max_abs_dlnsig"]:.2e} of size {hv[dn]["size_dlnsig"]:.2e} dlnsig '
        f'(worst bin {j[0]} col {nm[j[1]]}); slope diff {hv[dn]["slope_max_abs_dlnsig"]:.1e} of {hv[dn]["slope_size"]:.1e}',
        flush=True,
    )
R["hvp"] = hv
json.dump(R, open(a.out, "w"), indent=1, default=str)

# ---------------- internal finite-difference consistency, all 770 bins ----------------
STEPS = tuple(float(z) for z in a.fd_steps.split(","))
fd = {}
dirs = {
    n: {n: 1.0}
    for n in (
        "hq_blend",
        "hq_blend_c",
        "hq_mum_b",
        "hq_mum_c",
        "hq_tnp_cs_b",
        "hq_tnp_cs_c",
        "hq_tnp_cusp_b",
        "hq_tnp_cusp_c",
        "hq_tnp_beam_b",
        "hq_tnp_beam_c",
        "hq_tnp_primary2_b",
        "hq_tnp_primary2_c",
        "pdf_eig0",
        "pdf_eig28",
        "alphas",
    )
}
dirs["mixed"] = {
    "hq_blend": 1.0,
    "hq_mum_b": 1.0,
    "np_eff_lambda2": 0.5,
    "tnp_gamma_nu": 0.5,
    "pdf_eig28": 0.5,
}
vA_all, JA_all = ev["A"]
for dn, w in dirs.items():
    d = np.zeros(len(names))
    for n, c in w.items():
        d[ix(n)] = c
    scale = 1e-3 if dn == "alphas" else 1.0
    d *= scale
    slope = JA_all @ d
    Hc = np.asarray(x.tf_fn.hvp(A, d), float)
    best_v, best_j = np.inf, np.inf
    rows = []
    for h in STEPS:
        vp, Jp = (np.asarray(z, float) for z in x.values_and_jacobian(A + h * d))
        vm, Jm = (np.asarray(z, float) for z in x.values_and_jacobian(A - h * d))
        ev_ = np.max(np.abs((vp - vm) / (2 * h) - slope) / vA_all)
        ej = np.max(np.abs((Jp - Jm) / (2 * h) - Hc) / vA_all[:, None])
        rows.append((h, float(ev_), float(ej)))
        best_v, best_j = min(best_v, ev_), min(best_j, ej)
    fd[dn] = dict(
        steps=rows,
        best_slope_err_dlnsig=float(best_v),
        slope_size=float(np.max(np.abs(slope) / vA_all)),
        best_hvp_err_dlnsig=float(best_j),
        hvp_size=float(np.max(np.abs(Hc) / vA_all[:, None])),
    )
    print(
        f'FD {dn:18s}: slope err {best_v:.1e} of {fd[dn]["slope_size"]:.1e}; HVP err {best_j:.1e} of {fd[dn]["hvp_size"]:.1e}'
        f" (dlnsig, best over steps)",
        flush=True,
    )
    R["internal_fd"] = fd
    json.dump(R, open(a.out, "w"), indent=1, default=str)
R["internal_fd"] = fd

# ---------------- fingerprint refusal ----------------
if not a.no_refusal:
    c = configparser.ConfigParser(inline_comment_prefixes="#", interpolation=None)
    c.optionxform = str
    c.read(a.card)
    c["Nonperturbative"]["softplus_s"] = "0.03"
    fdesc, bad = tempfile.mkstemp(
        suffix="_bad.conf", dir=os.path.dirname(os.path.abspath(a.out))
    )
    with os.fdopen(fdesc, "w") as f:
        c.write(f)
    try:
        ScetlibADXsec(bad, a.cache, threads=2)
        R["refusal_softplus_s_0p03"] = "LOADED (no refusal!)"
    except Exception as e:  # noqa: BLE001
        R["refusal_softplus_s_0p03"] = f"refused: {type(e).__name__}: {str(e)[:300]}"
    os.remove(bad)
    print("REFUSAL test:", R["refusal_softplus_s_0p03"], flush=True)

R["peak_rss_GiB"] = mem()
np.savez(
    os.path.splitext(a.out)[0] + "_evals.npz",
    bins=B,
    names=np.array(names),
    **{f"{k}_v": v for k, (v, J) in ev.items()},
    **{f"{k}_J": J for k, (v, J) in ev.items()},
    **{f"point_{k}": p for k, p in pts.items()},
)
json.dump(R, open(a.out, "w"), indent=1, default=str)
print("CHECK DONE", flush=True)
