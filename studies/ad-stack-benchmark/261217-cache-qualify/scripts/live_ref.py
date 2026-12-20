#!/usr/bin/env python3
"""Live SCETlib reference on a spread of bins of the hq_btqt_s24_261215 cache (task
ad-stack-benchmark/261217-cache-qualify). Adapted from qed-bprime-central/261109-bprime-cache-build
live_reference.py. No cache: the calculation is rebuilt from the runcard with WRemnants'
xsec_backend.configure (the same call ScetlibADXsec makes), on the cache's own SCETlib tree.

Legs (one per process):
  anchor  card as is. Nodes adapt at A (first call, bin by bin, timed) and are then FROZEN
          (set_gradient_node_cache): evaluations at A again (bitwise check), at the displaced
          point K, and +-h along a few directions for finite-difference HVPs (live d J / d v).
  pdf1    card with [QCD] pdf_member = 1 (= cache pdf_eig0 = +1), evaluated at the anchor.
  pdf57   card with pdf_member = 57 (= cache pdf_eig28 = +1).
  as120   card with pdf_set = CT18ZNNLO_as_0120, alphas_mu0 = 0.120 (= cache alphas = 0.120).
  hqcfg   card with the b window edges x2 and the charm matching scale x0.5, i.e. the native
          (non-AD) meaning of cache hq_blend = +1, hq_mum_c = -1 (Arne's Stage 23 convention
          base * 2**theta).

   live_ref.py --leg <leg> --card <conf> --cache <merged.npz> --out <npz> [--threads N]
"""
import argparse, configparser, contextlib, io, os, sys, tempfile, time
import numpy as np
from wremnants.postprocessing.scetlib_ad.xsec_backend import configure

ap = argparse.ArgumentParser()
ap.add_argument(
    "--leg", required=True, choices=["anchor", "pdf1", "pdf57", "as120", "hqcfg", "hq"]
)
ap.add_argument("--card", required=True)
ap.add_argument("--cache", required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--threads", type=int, default=8)
a = ap.parse_args()

# (Q_lo, Q_hi, Y_lo, Y_hi, qT_lo, qT_hi); b window qT [2.375, 9.5], c window qT [0.7, 2.8]
BINS = np.array(
    [
        [60, 120, 0.0, 0.15, 0.0, 0.5],  # lowest qT, central
        [60, 120, 2.0, 2.5, 0.0, 0.5],  # lowest qT, forward (Arne pilot)
        [60, 120, 0.0, 0.15, 1.5, 2.0],  # inside the c window (Arne pilot)
        [60, 120, 0.0, 0.15, 4.5, 5.0],  # inside the b window (Arne pilot)
        [60, 120, 1.8, 2.0, 8.5, 9.0],  # top of the b window, forward
        [60, 120, 0.9, 1.1, 30.0, 31.0],  # above the windows (Arne pilot)
        [60, 120, 2.0, 2.5, 80.0, 90.0],  # high qT, forward
    ],
    dtype="<f8",
)
if (
    os.environ.get("QUAL_BINSET") == "nnls"
):  # the two bins with the largest NNLS rule-fit residual
    BINS = np.array(
        [[60, 120, 2.0, 2.5, 1.0, 1.5], [60, 120, 1.8, 2.0, 1.0, 1.5]], dtype="<f8"
    )
if os.environ.get("QUAL_BINS"):  # smoke tests: a subset of the rows
    BINS = BINS[[int(i) for i in os.environ["QUAL_BINS"].split(",")]]

with np.load(a.cache, allow_pickle=False) as d:
    names = [str(n) for n in d["names"]]
    anchor = np.asarray(d["anchor"], float)
ix = names.index


def point(**kw):
    p = anchor.copy()
    for n, v in kw.items():
        p[ix(n)] = v
    return p


# displaced point K: every HQ coordinate, NP, a few TNPs and kappa_R off the anchor
K = point(
    hq_mum_b=0.5,
    hq_mum_c=-0.5,
    hq_tnp_cs_b=0.5,
    hq_tnp_cs_c=-0.5,
    hq_tnp_cusp_b=0.5,
    hq_tnp_cusp_c=-0.5,
    hq_tnp_beam_b=0.5,
    hq_tnp_beam_c=-0.5,
    hq_tnp_primary2_b=0.5,
    hq_tnp_primary2_c=-0.5,
    hq_blend=0.5,
    hq_blend_c=-0.5,
    np_eff_lambda2=0.42,
    np_gnu_lambda2=0.16,
    np_eff_delta_lambda2=0.01,
    tnp_gamma_nu=0.5,
    tnp_b_qqV=0.5,
    scale_kappa_R=1.15,
)
# finite-difference HVP directions (unit vectors / mixed), step H
DIRS = {
    "hq_blend": {"hq_blend": 1.0},
    "hq_blend_c": {"hq_blend_c": 1.0},
    "hq_mum_b": {"hq_mum_b": 1.0},
    "hq_mum_c": {"hq_mum_c": 1.0},
    "hq_tnp_cs_b": {"hq_tnp_cs_b": 1.0},
    "np_eff_lambda2": {"np_eff_lambda2": 1.0},
    "mixed": {
        "hq_blend": 1.0,
        "hq_mum_b": 1.0,
        "np_eff_lambda2": 0.5,
        "tnp_gamma_nu": 0.5,
    },
}
H = 1e-3


def card_variant():
    c = configparser.ConfigParser(inline_comment_prefixes="#", interpolation=None)
    c.optionxform = str
    c.read(a.card)
    if a.leg == "anchor":
        return a.card
    if a.leg == "pdf1":
        c["QCD"]["pdf_member"] = "1"
    elif a.leg == "pdf57":
        c["QCD"]["pdf_member"] = "57"
    elif a.leg == "as120":
        c["QCD"]["pdf_set"] = "CT18ZNNLO_as_0120"
        c["QCD"]["alphas_mu0"] = "0.120"
        # 'auto' masses come from the PDF set's info (as_0120: m_c 1.3); the cache's alphaS member is a
        # replay of the CENTRAL calculation (masses 4.75 / 1.4 fixed at configure) with the member PDF,
        # so pin the resolved central masses for a like-for-like comparison
        for k, v in (
            ("bottom_mass", "4.75"),
            ("bottom_threshold", "4.75"),
            ("charm_mass", "1.4"),
            ("charm_threshold", "1.4"),
        ):
            c["Heavy_quarks"][k] = v
    elif (
        a.leg == "hq"
    ):  # QUAL_HQ="blend=1,mumc=-1": native card change for each HQ window/scale coordinate
        base = {
            "blend": (("bottom_mass_blend_lo", 2.375), ("bottom_mass_blend_hi", 9.5)),
            "blend_c": (("charm_mass_blend_lo", 0.7), ("charm_mass_blend_hi", 2.8)),
            "mumb": (("bottom_mass_mum_factor", 1.0),),
            "mumc": (("charm_mass_mum_factor", 1.0),),
        }
        for k, th in HQ_THETA.items():
            for key, b0 in base[k]:
                c["Heavy_quarks"][key] = repr(b0 * 2.0**th)
    elif a.leg == "hqcfg":
        # resolved 'auto' values printed by SCETlib for this card: b window qT [2.375, 9.5], m_c mum 1
        c["Heavy_quarks"]["bottom_mass_blend_lo"] = repr(2.375 * 2.0)
        c["Heavy_quarks"]["bottom_mass_blend_hi"] = repr(9.5 * 2.0)
        c["Heavy_quarks"]["charm_mass_mum_factor"] = repr(1.0 * 0.5)
    fd, path = tempfile.mkstemp(
        suffix=f"_{a.leg}.conf", dir=os.path.dirname(os.path.abspath(a.out))
    )
    with os.fdopen(fd, "w") as f:
        c.write(f)
    return path


HQ_THETA = {
    kv.split("=")[0]: float(kv.split("=")[1])
    for kv in os.environ.get("QUAL_HQ", "").split(",")
    if kv
}
HQ_NAME = {
    "blend": "hq_blend",
    "blend_c": "hq_blend_c",
    "mumb": "hq_mum_b",
    "mumc": "hq_mum_c",
}
LEG_POINT = {
    "hq": point(**{HQ_NAME[k]: v for k, v in HQ_THETA.items()}),
    "anchor": anchor,
    "pdf1": point(pdf_eig0=1.0),
    "pdf57": point(pdf_eig28=1.0),
    "as120": point(alphas=0.120),
    "hqcfg": point(hq_blend=1.0, hq_mum_c=-1.0),
}

card = card_variant()
t0 = time.time()
with contextlib.redirect_stdout(io.StringIO()) as so:
    _, sigma = configure(card, a.threads)
print(so.getvalue()[-3000:], flush=True)
pieces = sigma.sub_pieces()
hq = pieces[0].heavy_quark()
print(
    f"[{a.leg}] configured in {time.time() - t0:.0f} s; b window [{hq.blend_qT_lo()}, {hq.blend_qT_hi()}], "
    f"c window [{hq.charm_blend_qT_lo()}, {hq.charm_blend_qT_hi()}], mum b {hq.mum_factor} c {hq.charm_mum_factor}",
    flush=True,
)
pnames = [list(pc.gradient_param_names()) for pc in pieces]
print(f"[{a.leg}] live params per piece: {[len(x) for x in pnames]}", flush=True)
missing = [n for n in names if not n.startswith("pdf_eig") and n not in pnames[0]]
extra = [n for n in pnames[0] if n not in names]
print(
    f"[{a.leg}] cache non-pdf names missing on the live singular piece: {missing}; live-only: {extra}",
    flush=True,
)


def evaluate(p, tag, rows=None, per_bin=False):
    rows = np.arange(len(BINS)) if rows is None else rows
    v = np.zeros(len(rows))
    J = np.full((len(rows), len(names)), np.nan)
    have = np.zeros(len(names), bool)
    for piece, pn in zip(pieces, pnames):
        q = np.asarray(piece.gradient_central(), float)
        for i, n in enumerate(pn):
            if n in names:
                q[i] = p[ix(n)]
        t1 = time.time()
        if per_bin:
            vv = np.zeros(len(rows))
            gg = np.zeros((len(rows), len(pn)))
            for k, r in enumerate(rows):
                t2 = time.time()
                x, g = piece.sigma_binned_batch(BINS[r : r + 1], q, None)
                vv[k] = np.asarray(x)[0]
                gg[k] = np.asarray(g)[0]
                print(
                    f"  {tag}: piece[{len(pn)}] bin {r} {BINS[r].tolist()} {time.time() - t2:.0f} s",
                    flush=True,
                )
        else:
            vv, gg = piece.sigma_binned_batch(BINS[rows], q, None)
        print(
            f"  {tag}: piece with {len(pn)} params {time.time() - t1:.0f} s", flush=True
        )
        v += np.asarray(vv)
        gg = np.asarray(gg)
        for i, n in enumerate(pn):
            if n in names:
                k = ix(n)
                if not have[k]:
                    J[:, k] = 0.0
                    have[k] = True
                J[:, k] += gg[:, i]
    return v, J


out = {
    "bins": BINS,
    "names": np.array(names),
    "anchor": anchor,
    "leg": a.leg,
    "point": LEG_POINT[a.leg],
    "live_names_sing": np.array(pnames[0]),
    "live_names_nons": np.array(pnames[1]),
}
out["v"], out["J"] = evaluate(LEG_POINT[a.leg], f"{a.leg} adapt", per_bin=True)
try:
    eb = [pieces[1].fo_bin_error_budget(*row) for row in BINS]
    out["fo_err_total"] = np.array([float(e["total"]) for e in eb])
    print(
        f'  FO integration error budget (total) per bin: {out["fo_err_total"]}',
        flush=True,
    )
except Exception as e:  # noqa: BLE001
    print(f"  no fo_bin_error_budget: {e}", flush=True)
np.savez(a.out, **out)
if a.leg == "anchor":
    v2, J2 = evaluate(anchor, "A again (frozen)")
    out["A_repeat_bitwise"] = bool(
        np.array_equal(v2, out["v"])
        and np.array_equal(np.nan_to_num(J2), np.nan_to_num(out["J"]))
    )
    print(f'  A repeat bitwise: {out["A_repeat_bitwise"]}', flush=True)
    out["point_K"] = K
    out["K_v"], out["K_J"] = evaluate(K, "frozen K")
    out["point_W"] = LEG_POINT["hqcfg"]
    out["W_v"], out["W_J"] = evaluate(
        LEG_POINT["hqcfg"], "frozen W (hq_blend=1, hq_mum_c=-1)"
    )
    np.savez(a.out, **out)
    for dn, w in DIRS.items():
        dv = np.zeros(len(names))
        for n, c in w.items():
            dv[ix(n)] = c
        out[f"dir_{dn}"] = dv
        vp, Jp = evaluate(anchor + H * dv, f"+{dn}")
        vm, Jm = evaluate(anchor - H * dv, f"-{dn}")
        out[f"fdhvp_{dn}"] = (Jp - Jm) / (2 * H)
        out[f"fdslope_{dn}"] = (vp - vm) / (2 * H)
        np.savez(a.out, **out)
    out["H"] = H
np.savez(a.out, **out)
if card != a.card:
    os.remove(card)
print(f"[{a.leg}] wrote {a.out} in {(time.time() - t0) / 60:.1f} min", flush=True)
