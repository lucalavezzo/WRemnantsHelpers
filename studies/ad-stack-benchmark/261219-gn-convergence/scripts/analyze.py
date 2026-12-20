#!/usr/bin/env python3
"""analyze.py <run>...  (in the v69 container, PYTHONPATH = bench-wrem rabbit + wremnants + wums)
Per run: from the log -> iterations, termination message/status, final loss, barrier/optimality (trust-constr),
minimize() wall; from time_v.txt -> wall, CPU-s, max RSS; counts.txt -> LG/HVP counts; perf_interval.csv -> CPU-s.
Endpoint (snapshot x) vs E1's minimum: max |dx|/sigma_E1 (sigma from E1's post-fit cov), alphaS dx/sigma, and the
NPDomainConstraints values recomputed from the physical NP lambdas (unit reparam: anchor + width*theta) so that
unconstrained runs get them too. Checked against E1/G3's logged constraint_values."""
import collections, glob, json, os, re, sys
import h5py
import numpy as np

CE = "/ceph/submit/data/group/cms/store/user/lavezzo/alphaS"
E1 = f"{CE}/261218_timed_fits/E1"
ELOSS = 367.13772  # E1/E0 minimum (E1 367.1377217728, E0 367.1377218 at it 107)

from wremnants.postprocessing.scetlib_ad import np_damping_wall as ndw
from wremnants.postprocessing.scetlib_ad import params as adp

ANCH = {"lambda2": 0.4, "lambda4": 0.4, "delta_lambda2": 0.0, "lambda2_nu": 0.15}
S = 0.02


def phys(names, x):
    d = dict(zip(names, x))
    return {n: ANCH[n] + adp.reparam(n)[1][0] * d[n] for n in ANCH}


def constraints(v):
    c1 = v["lambda2_nu"]
    l2 = ndw.l2_rapidity(v["lambda2"], None, None, S)
    c2 = 3.0 * 1.0 * v["lambda4"] + l2**3
    slope = S * ndw._softplus_q(S)
    c3 = float(
        ndw._softplus_union(
            np.float64(v["delta_lambda2"] / slope),
            np.float64(v["lambda4"] / ndw.SOFTPLUS_UNION_QUARTIC_SCALE),
        )
    )
    return [float(c1), float(c2), c3]


def snap(path):
    with h5py.File(path) as f:
        return [n.decode() for n in f["parms"][:]], np.array(f["x"][:])


def e1_sigma():
    from rabbit import io_tools

    fr = io_tools.get_fitresult(f"{E1}/fitresults_E1.hdf5")
    p = fr["parms"].get()
    names = list(p.axes[0])
    return dict(zip(names, np.sqrt(np.diag(fr["cov"].get().values()))))


def parse_log(log):
    it, loss, opt, bar, msg, status, tmin, cons = (
        None,
        None,
        None,
        None,
        None,
        None,
        None,
        None,
    )
    for line in open(log, errors="replace"):
        m = re.search(r"Iteration (\d+): loss ([-0-9.eE+]+)", line)
        if m:
            it, loss = int(m.group(1)), float(m.group(2))
        m = re.search(
            r"trust-constr: optimality ([-0-9.e+]+) .* barrier ([-0-9.e+]+)", line
        )
        if m:
            opt, bar = float(m.group(1)), float(m.group(2))
        m = re.search(r"message: (.*?)(\x1b|$)", line)
        if m:
            msg = m.group(1).strip()
        m = re.search(r"^\S+\s+status: (-?\d+)", line)
        if m:
            status = int(m.group(1))
        m = re.search(r"\[timing\] fitter.minimize\(\): ([0-9.]+) s", line)
        if m:
            tmin = float(m.group(1))
        m = re.search(r"'constraint_values': \[([^\]]*)\]", line)
        if m:
            cons = [float(v) for v in m.group(1).split(",")]
        m = re.search(r"minimizer status: (\{.*\})", line)
        if m:
            mm = re.search(r"'nit': (\d+)", line)
            if mm:
                it = int(mm.group(1))
            mm = re.search(r"'message': '([^']*)'", line)
            if mm:
                msg = mm.group(1)
            mm = re.search(r"'status': (-?\d+)", line)
            if mm:
                status = int(mm.group(1))
            mm = re.search(r"'barrier_parameter': ([-0-9.eE+]+)", line)
            if mm:
                bar = float(mm.group(1))
            mm = re.search(r"'restarts': (\d+)", line)
            if mm:
                msg = f"{msg} (restarts {mm.group(1)})"
    return dict(
        iterations=it,
        final_loss=loss,
        optimality=opt,
        barrier=bar,
        message=msg,
        status=status,
        minimize_s=tmin,
        logged_constraints=cons,
    )


def time_v(path):
    d = {}
    if not os.path.exists(path):
        return d
    for line in open(path):
        if "Elapsed (wall" in line:
            t = line.split(": ")[-1].strip().split(":")
            s = 0.0
            for v in t:
                s = s * 60 + float(v)
            d["wall_s"] = s
        if "User time" in line:
            d["user_s"] = float(line.split(": ")[-1])
        if "System time" in line:
            d["sys_s"] = float(line.split(": ")[-1])
        if "Maximum resident" in line:
            d["maxrss_gb"] = float(line.split(": ")[-1]) / 1048576
        if "Exit status" in line:
            d["exit"] = int(line.split(": ")[-1])
    return d


def counts(path):
    c = collections.Counter()
    if os.path.exists(path):
        for line in open(path):
            p = line.split()
            if len(p) >= 2:
                c[p[1]] += 1
    return dict(c)


def main():
    sig = e1_sigma()
    n1, x1 = snap(f"{E1}/snapshot_fitresults_E1.hdf5")
    out = {}
    ref = {
        "E1": f"{E1}/snapshot_fitresults_E1.hdf5",
        "G3": f"{CE}/261218_timed_fits/G3/snapshot_fitresults_G3.hdf5",
    }
    for r in sys.argv[1:]:
        d = (
            f"{CE}/261219_gn_convergence/{r}"
            if r not in ref
            else os.path.dirname(ref[r])
        )
        logs = sorted(glob.glob(f"{d}/fit_{r}_*.log"))
        res = parse_log(logs[-1]) if logs else {}
        res.update(time_v(f"{d}/time_v.txt"))
        res["counts"] = counts(f"{d}/counts.txt")
        sp = ref.get(r, f"{d}/snapshot_fitresults_{r}.hdf5")
        if os.path.exists(sp):
            n, x = snap(sp)
            with h5py.File(sp) as f:
                res["snapshot_reason"] = (
                    f.attrs.get("reason", b"").decode()
                    if isinstance(f.attrs.get("reason"), bytes)
                    else str(f.attrs.get("reason"))
                )
            assert n == n1
            pull = np.array(
                [(a - b) / sig[k] if sig[k] > 0 else 0.0 for k, a, b in zip(n, x, x1)]
            )  # frozen (sigma 0) -> 0
            i = int(np.argmax(np.abs(pull)))
            res["max_abs_dx_over_sigma"] = float(abs(pull[i]))
            res["max_dx_param"] = n[i]
            res["alphaS_dx_over_sigma"] = float(pull[n.index("alphaS")])
            top = np.argsort(-np.abs(pull))[:5]
            res["top5"] = {n[j]: round(float(pull[j]), 4) for j in top}
            res["np_phys"] = {k: round(v, 6) for k, v in phys(n, x).items()}
            res["constraints_recomputed"] = constraints(phys(n, x))
        if res.get("final_loss") is not None:
            res["dloss_vs_E1"] = res["final_loss"] - ELOSS
        out[r] = res
    print(json.dumps(out, indent=1, default=str))


main()
