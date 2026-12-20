#!/usr/bin/env python3
"""Structure of the merged cache + the per-bin rule-fit (NNLS) diagnostics stored in the rule blob
(task ad-stack-benchmark/261217-cache-qualify). Reads the npz only (no calculation).
   structure_rules.py <merged.npz> <runcard.conf> <out.json> [arne_cache_plan.json]
Per rule the blob stores resid (max|residual|/max|b| of the NNLS fit), n_iter and capped
(DrellYanAD.cpp save_bin_rules: rule_put(resid), rule_put(n_iter), rule_put(capped) right
before the member count), which scetlib_cache._parse_rules skips; we read them at those offsets.
"""
import configparser, hashlib, json, struct, sys
import numpy as np
import scetlib_cache as sc

npz, card, out = sys.argv[1:4]
R = {}
with np.load(npz, allow_pickle=False) as d:
    A = {k: d[k] for k in d.files}
names = [str(n) for n in A["names"]]
R["format"] = int(A["format"])
R["format_expected"] = sc.FORMAT
R["n_eig"] = int(A["n_eig"])
R["has_as"] = int(A["has_as"])
R["has_muf"] = int(A["has_muf"])
R["git"] = str(A["git"])
R["n_params"] = len(names)
R["names"] = names
exp = (
    [
        "alphas",
        "np_eff_lambda_inf",
        "np_eff_lambda2",
        "np_eff_lambda4",
        "np_eff_delta_lambda2",
        "np_gnu_lambda_inf",
        "np_gnu_lambda2",
        "np_gnu_lambda4",
        "np_gnu_b0_bmax",
    ]
    + [
        "tnp_" + t
        for t in (
            "gamma_cusp",
            "gamma_mu_q",
            "gamma_nu",
            "s",
            "b_qqV",
            "b_qqbarV",
            "b_qqS",
            "b_qqDS",
            "b_qg",
            "h_qqV",
        )
    ]
    + ["scale_kappa_R", "scale_x1", "scale_x2", "scale_x3", "scale_kappa_F"]
    + ["hq_mum_b", "hq_mum_c"]
    + [f"hq_tnp_{k}_{f}" for k in ("cs", "cusp", "beam", "primary2") for f in "bc"]
    + ["hq_blend", "hq_blend_c"]
    + [f"pdf_eig{i}" for i in range(29)]
)
R["names_equal_expected_registry"] = names == exp
R["names_same_set_as_expected"] = sorted(names) == sorted(exp)
R["anchor"] = dict(zip(names, A["anchor"].tolist()))
# bins vs the runcard grid
c = configparser.ConfigParser(inline_comment_prefixes="#", interpolation=None)
c.read(card)
g = {ax: json.loads(c[f"Grid_{ax}"]["values"]) for ax in ("Q", "Y", "qT")}
grid = np.array(
    [
        [q0, q1, y0, y1, t0, t1]
        for q0, q1 in zip(g["Q"][:-1], g["Q"][1:])
        for t0, t1 in zip(g["qT"][:-1], g["qT"][1:])
        for y0, y1 in zip(g["Y"][:-1], g["Y"][1:])
    ],
    float,
)
b = A["bins"]
R["n_bins"] = int(len(b))
R["n_unique_bins"] = len({tuple(r) for r in b})
R["bins_equal_runcard_grid_in_order"] = bool(np.array_equal(b, grid))
R["bins_same_set_as_runcard_grid"] = sorted(map(tuple, b)) == sorted(map(tuple, grid))
if len(sys.argv) > 4:
    plan = json.load(open(sys.argv[4]))
    R["bins_equal_arne_stage23_full_grid"] = bool(
        np.array_equal(b, np.asarray(plan["full_grid"]))
    )
# rule blob
buf = memoryview(A["rules"].tobytes())
P = sc.parse_rule_blob(buf)
R["rule_version"] = P["version"]
R["rule_opts"] = P["opts"]
R["rule_meta"] = P["meta"]
fp = P["fingerprint"]
R["rule_fingerprint_len"] = len(fp)
R["rule_fingerprint_sha256"] = hashlib.sha256(fp).hexdigest()
try:
    R["rule_fingerprint_text_head"] = fp[:400].decode("utf-8", "replace")
except Exception:  # noqa: BLE001
    pass
R["rule_anchor_equals_npz_anchor"] = bool(np.array_equal(P["anchor"], A["anchor"]))
rules = P["rules"]
R["n_rules"] = len(rules)
R["n_unique_rule_keys"] = len({r["key"] for r in rules})
resid, nit, cap = [], [], []
for r in rules:
    nv_at = r["shared"][1]
    rr = struct.unpack("<d", bytes(buf[nv_at - 13 : nv_at - 5]))[0]
    assert rr == r["resid"] or (np.isnan(rr) and np.isnan(r["resid"])), (rr, r["resid"])
    resid.append(rr)
    nit.append(struct.unpack("<I", bytes(buf[nv_at - 5 : nv_at - 1]))[0])
    cap.append(buf[nv_at - 1])
resid, nit, cap = np.array(resid), np.array(nit), np.array(cap)
keyq = np.array([struct.unpack("<6d", r["key"]) for r in rules])
R["rule_keys_equal_bins_in_order"] = bool(np.array_equal(keyq, b))
R["n_var_per_rule"] = sorted(set(int(r["n_var"]) for r in rules))
R["nnls"] = dict(
    n_capped=int((cap != 0).sum()),
    capped_bins=[b[i].tolist() for i in np.where(cap != 0)[0]],
    n_iter_max=int(nit.max()),
    n_iter_median=float(np.median(nit)),
    n_iter_min=int(nit.min()),
    resid_max=float(np.nanmax(resid)),
    resid_median=float(np.nanmedian(resid)),
    resid_n_nan=int(np.isnan(resid).sum()),
    worst_resid_bins=[
        (b[i].tolist(), float(resid[i]), int(nit[i]))
        for i in np.argsort(-np.nan_to_num(resid))[:8]
    ],
    most_iter_bins=[
        (b[i].tolist(), int(nit[i]), float(resid[i])) for i in np.argsort(-nit)[:8]
    ],
)
np.savez(out.replace(".json", "_nnls.npz"), bins=b, resid=resid, n_iter=nit, capped=cap)
# FO blob
try:
    F = sc.parse_fo_blob(memoryview(A["fo"].tobytes()))
    R["fo_blob"] = {
        k: (v if isinstance(v, (int, float, str)) else str(type(v)))
        for k, v in F.items()
        if k in ("version", "n_bins", "n_nodes", "fingerprint")
    } | {"keys": sorted(F.keys())}
except Exception as e:  # noqa: BLE001
    R["fo_blob_error"] = repr(e)
json.dump(R, open(out, "w"), indent=1, default=str)
print(
    json.dumps(
        {
            k: v
            for k, v in R.items()
            if k not in ("names", "anchor", "rule_fingerprint_text_head")
        },
        indent=1,
        default=str,
    )
)
