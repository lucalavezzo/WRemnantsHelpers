"""Per-call benchmark of the SCETlib-AD calls a rabbit fit makes (ad-stack-benchmark, L7).

Builds the REAL objects of a fit -- rabbit's own argument parser and defaults, FitInputData,
SCETlibADParamModel (-> ScetlibADXsec -> ScetlibCachedXsecTF), rabbit's Fitter -- and times
the fitter's own entry points, which are what the minimiser and the post-fit call:

  lg          fitter.loss_val_grad()               at a fresh point (one SCETlib replay)
  hvp_first   fitter.loss_val_grad_hessp(d)        first HVP at that point (after its lg)
  hvp_next    fitter.loss_val_grad_hessp(d')       further HVPs at the same point (new d')
  hess_1..3   fitter.loss_val_grad_hess()          the post-fit dense Hessian (tape.jacobian),
                                                   requested 3x at one fresh point
  seq         a scripted stock-minimiser call sequence + post-fit, for HVP COUNTS (!43)

Every measured call records wall time, process CPU time (all threads; user/sys split),
the call's own peak RSS (VmHWM reset before it) and how many SCETlib HVPs were requested
(_hvp_memo, non-zero directions) and executed (ScetlibCachedXsecTF.hvp) and how many
values_and_jacobian replays happened inside it. Warm-up calls (tf.function tracing, first
fixed-order muF polynomial build, ...) are recorded but excluded from the statistics.

Timing HARD RULE (study LOGBOOK) by construction: the process pins itself to --cores BEFORE
importing numpy/TensorFlow/SCETlib (every thread inherits the mask), refuses a core list that
contains two hyperthreads of one physical core unless --allow-smt, refuses to start if another
live harness holds any of these cores or their HT siblings (registry in /tmp), passes
threads=--threads (default 128) to the param model, and records the core list, the nproc the
job sees, the node load average and the per-CPU busy fraction of its cores and their
siblings at start, during (sampler thread) and at the end.

A variant is only paths (see env_incontainer.sh); the imported module files and their
hashes are recorded so the JSON proves which build ran. Run through run_bench.sh.
"""

import argparse
import json
import os
import socket
import subprocess
import sys
import threading
import time

REGISTRY = "/tmp/ad-stack-bench-cores"


# --------------------------------------------------------------------------- pinning (stdlib)
def parse_cpulist(s):
    out = []
    for part in str(s).split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            a, b = part.split("-")
            out.extend(range(int(a), int(b) + 1))
        else:
            out.append(int(part))
    return sorted(set(out))


def siblings(cpu):
    p = f"/sys/devices/system/cpu/cpu{cpu}/topology/thread_siblings_list"
    try:
        with open(p) as f:
            return set(parse_cpulist(f.read().strip()))
    except OSError:
        return {cpu}


def numa_node(cpu):
    base = f"/sys/devices/system/cpu/cpu{cpu}"
    try:
        for n in os.listdir(base):
            if n.startswith("node") and n[4:].isdigit():
                return int(n[4:])
    except OSError:
        pass
    return -1


def read_proc_stat():
    t = {}
    with open("/proc/stat") as f:
        for line in f:
            if line.startswith("cpu") and line[3].isdigit():
                v = line.split()
                vals = list(map(int, v[1:]))
                idle = vals[3] + (vals[4] if len(vals) > 4 else 0)
                t[int(v[0][3:])] = (sum(vals), idle)
    return t


def busy_fraction(cpus, dt=1.0):
    """Mean and max busy fraction of each cpu set in `cpus` (dict name -> list), over dt s."""
    a = read_proc_stat()
    time.sleep(dt)
    b = read_proc_stat()
    res = {}
    for name, lst in cpus.items():
        fr = []
        for c in lst:
            if c in a and c in b:
                tot = b[c][0] - a[c][0]
                idl = b[c][1] - a[c][1]
                fr.append(1.0 - idl / tot if tot > 0 else 0.0)
        res[name] = {
            "mean": round(sum(fr) / len(fr), 3) if fr else None,
            "max": round(max(fr), 3) if fr else None,
        }
    return res


def pid_alive(pid):
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


def claim_cores(cores, sib_all, label):
    """Refuse to start if a live harness holds any of our cores or their siblings."""
    os.makedirs(REGISTRY, exist_ok=True)
    mine = set(cores) | set(sib_all)
    for fn in os.listdir(REGISTRY):
        if not fn.endswith(".json"):
            continue
        p = os.path.join(REGISTRY, fn)
        try:
            with open(p) as f:
                rec = json.load(f)
        except (OSError, ValueError):
            continue
        if rec.get("host") != socket.gethostname():
            continue
        if not pid_alive(int(rec["pid"])):
            continue
        theirs = set(rec["cores"]) | set(rec["siblings"])
        clash = sorted(mine & theirs)
        if clash:
            raise SystemExit(
                f"REFUSED: harness pid {rec['pid']} ({rec.get('label')}) holds cores/siblings "
                f"{clash[:10]}{'...' if len(clash) > 10 else ''}; the timing HARD RULE needs "
                "disjoint physical cores. Pick another --cores set."
            )
    p = os.path.join(REGISTRY, f"{os.getpid()}.json")
    with open(p, "w") as f:
        json.dump(
            {
                "pid": os.getpid(),
                "host": socket.gethostname(),
                "label": label,
                "cores": list(cores),
                "siblings": sorted(sib_all),
                "started": time.strftime("%Y-%m-%d %H:%M:%S"),
            },
            f,
        )
    return p


def user_thread_count():
    try:
        out = subprocess.run(
            ["ps", "-L", "-u", str(os.getuid()), "--no-headers"],
            capture_output=True,
            text=True,
            timeout=30,
        ).stdout
        return out.count("\n")
    except Exception:
        return -1


# --------------------------------------------------------------------------- args
ap = argparse.ArgumentParser(
    description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
)
ap.add_argument(
    "--label", required=True, help="variant label (goes into the JSON and its name)"
)
ap.add_argument(
    "--cores", required=True, help="CPU list to pin to, e.g. 0-127 (physical cores)"
)
ap.add_argument(
    "--threads", type=int, default=128, help="SCETlib threads (param model threads=)"
)
ap.add_argument(
    "--allow-smt", action="store_true", help="allow two HT siblings in --cores"
)
ap.add_argument(
    "--debug",
    action="store_true",
    help="mark the output as a DEBUG run (not a benchmark result)",
)
ap.add_argument(
    "--card", required=True, help="rabbit input hdf5 (production card or synthetic)"
)
ap.add_argument("--cache", required=True, help="cache .npz")
ap.add_argument(
    "--conf", default=None, help="cache runcard (default <cache stem>.conf)"
)
ap.add_argument(
    "--pm-args",
    default="",
    help="extra SCETlibADParamModel spec tokens, space separated",
)
ap.add_argument(
    "--pm-drop",
    default="",
    help="comma list of rabbit-facing names to drop from the DEFAULT fitted set (writes a "
    "fit_params= token): for a small debug cache on which some parameters are inert",
)
ap.add_argument(
    "--rabbit-args",
    default="",
    help="extra rabbit_fit.py options as in the real fit, e.g. '-r <wall> <map>'",
)
ap.add_argument("--out", required=True, help="output directory (JSON + npz)")
ap.add_argument("--reps", type=int, default=5, help="measured repetitions of lg/hvp")
ap.add_argument("--warmup", type=int, default=1, help="warm-up repetitions (excluded)")
ap.add_argument(
    "--hvp-per-point", type=int, default=3, help="HVPs per point (1 first + n-1 next)"
)
ap.add_argument(
    "--hess-reps",
    type=int,
    default=1,
    help="measured dense-Hessian points (each one is already ~n_params HVPs)",
)
ap.add_argument(
    "--hess-warmup",
    type=int,
    default=1,
    help="warm-up dense-Hessian points (one Hessian each, excluded)",
)
ap.add_argument(
    "--hess-repeat", type=int, default=3, help="dense Hessians per point (post-fit: 3)"
)
ap.add_argument(
    "--hess-profiles", default="T", help="profile flag per repeat, cycled (T/F)"
)
ap.add_argument(
    "--step", type=float, default=0.02, help="point displacement scale (fit units)"
)
ap.add_argument(
    "--point-mode",
    choices=["displaced", "nudge"],
    default="displaced",
    help="displaced: every point moves all param-model parameters by ~step "
    "(transition points included, so muF refits are paid as in a fit step); "
    "nudge: 1e-9 moves of one parameter (pure replay, no refits)",
)
ap.add_argument(
    "--seq-iters", type=int, default=4, help="sequence: minimiser iterates (0: skip)"
)
ap.add_argument("--seq-cg", type=int, default=6, help="sequence: CG HVPs per iterate")
ap.add_argument(
    "--seq-reject-every",
    type=int,
    default=2,
    help="sequence: every n-th iterate's trial step is rejected (0: never)",
)
ap.add_argument(
    "--seq-hess", type=int, default=3, help="sequence: post-fit dense Hessians"
)
ap.add_argument(
    "--skip", default="", help="comma list of blocks to skip: lg,hvp,hess,seq"
)
ap.add_argument(
    "--sample-every", type=float, default=15.0, help="load sampler period [s]"
)
ap.add_argument(
    "--second-order",
    choices=["on", "off"],
    default="on",
    help="off: SCETlib's second-order term switched off for every call (the Gauss-Newton "
    "curvature of !47 / WRemnants #806); refused if the variant has no switch",
)
ap.add_argument("--seed", type=int, default=12345)
# 261217-percall-timings: memory-state controls. On submit82 (THP "always", defrag "madvise", NUMA balancing on,
# node page caches nearly full) the huge-page coverage and the NUMA placement of a ~190 GB load depend on the node's
# state at load time and drift during the run (khugepaged), moving the per-call cost by 10-20 %.
ap.add_argument(
    "--thp",
    choices=["default", "off"],
    default="default",
    help="off: prctl(PR_SET_THP_DISABLE) before any allocation: every run on 4 kB pages",
)
ap.add_argument(
    "--membind",
    choices=["none", "local"],
    default="none",
    help="local: set_mempolicy(MPOL_BIND) to the NUMA node(s) of --cores before any allocation",
)
args = ap.parse_args()

skip = set(s for s in args.skip.split(",") if s)

# --------------------------------------------------------------------------- pin FIRST
cores = parse_cpulist(args.cores)
sib_of = {c: siblings(c) - {c} for c in cores}
sib_all = set().union(*sib_of.values()) - set(cores) if cores else set()
smt_pairs = [(c, s) for c in cores for s in sib_of[c] if s in cores and s > c]
if smt_pairs and not args.allow_smt:
    raise SystemExit(
        f"REFUSED: --cores holds HT siblings of one physical core, e.g. {smt_pairs[:4]}; "
        "use one hyperthread per physical core (or --allow-smt)"
    )
os.sched_setaffinity(0, cores)
aff = sorted(os.sched_getaffinity(0))
if aff != cores:
    raise SystemExit(
        f"REFUSED: affinity is {aff[:8]}..., not the requested {cores[:8]}..."
    )
registry_file = claim_cores(cores, sib_all, args.label)

import ctypes  # noqa: E402

_libc = ctypes.CDLL(None, use_errno=True)
MEMCTL = {"thp": args.thp, "membind": args.membind}
if args.thp == "off":
    if _libc.prctl(41, 1, 0, 0, 0) != 0:  # PR_SET_THP_DISABLE
        raise SystemExit(
            f"prctl(PR_SET_THP_DISABLE) failed: errno {ctypes.get_errno()}"
        )
MEMCTL["thp_disabled"] = int(_libc.prctl(42, 0, 0, 0, 0))  # PR_GET_THP_DISABLE
if args.membind == "local":
    _nodes = sorted(set(numa_node(c) for c in cores))
    _mask = (ctypes.c_ulong * 2)()
    for _n in _nodes:
        _mask[_n // 64] |= 1 << (_n % 64)
    if (
        _libc.syscall(238, 2, _mask, 128) != 0
    ):  # set_mempolicy(MPOL_BIND, mask, maxnode)
        raise SystemExit(
            f"set_mempolicy(MPOL_BIND, {_nodes}) failed: errno {ctypes.get_errno()}"
        )
    MEMCTL["bind_nodes"] = _nodes
print(f"[bench] memory controls: {MEMCTL}", flush=True)

# 261217-percall-timings: hardware counters for the whole process (user space; inherit=1, so every thread created
# after this point -- TF pools, SCETlib workers -- is counted, live threads included). CPU-seconds alone are not
# frequency-invariant (boost clocks move with the node's load); cycles and retired instructions are reported next
# to them. perf_event_paranoid=2 allows this for one's own process.
import struct  # noqa: E402


def _perf_open(config):
    attr = bytearray(128)
    struct.pack_into("IIQ", attr, 0, 0, 128, config)  # PERF_TYPE_HARDWARE
    struct.pack_into("Q", attr, 32, 1 | 2)  # TOTAL_TIME_ENABLED | RUNNING
    struct.pack_into(
        "Q", attr, 40, (1 << 1) | (1 << 5) | (1 << 6)
    )  # inherit, exclude_kernel, exclude_hv
    fd = _libc.syscall(298, ctypes.create_string_buffer(bytes(attr), 128), 0, -1, -1, 0)
    return fd if fd >= 0 else None


PERF_FD = {"cycles": _perf_open(0), "instructions": _perf_open(1)}


def perf_read():
    out = {}
    for k, fd in PERF_FD.items():
        if fd is None:
            out[k] = float("nan")
            continue
        v, en, run = struct.unpack("QQQ", os.read(fd, 24))
        out[k] = v * (en / run) if run else float("nan")
    return out


print(
    f"[bench] perf counters: {({k: fd is not None for k, fd in PERF_FD.items()})}",
    flush=True,
)


def mem_state(numa=True):
    """THP coverage and NUMA split of this process's pages (GB)."""
    out = {}
    try:
        with open("/proc/self/smaps_rollup") as f:
            for line in f:
                k = line.split(":")[0]
                if k in ("Rss", "AnonHugePages"):
                    out[k + "_GB"] = int(line.split()[1]) / 2**20
    except OSError:
        pass
    if not numa:
        return out
    try:
        tot = {}
        with open("/proc/self/numa_maps") as f:
            for line in f:
                for tok in line.split():
                    if (
                        tok[:1] == "N"
                        and "=" in tok
                        and tok[1 : tok.index("=")].isdigit()
                    ):
                        n, v = tok.split("=")
                        tot[n] = tot.get(n, 0) + int(v)
        out.update({f"{n}_GB_4k_equiv": v * 4 / 2**20 for n, v in tot.items()})
    except OSError:
        pass
    return out


def _release():
    try:
        os.remove(registry_file)
    except OSError:
        pass


import atexit  # noqa: E402

atexit.register(_release)

env_rec = {
    "label": args.label,
    "debug": bool(args.debug),
    "host": socket.gethostname(),
    "pid": os.getpid(),
    "argv": sys.argv,
    "start": time.strftime("%Y-%m-%d %H:%M:%S"),
    "cores": cores,
    "n_cores": len(cores),
    "ht_siblings_of_cores": sorted(sib_all),
    "numa_nodes_of_cores": sorted(set(numa_node(c) for c in cores)),
    "threads": args.threads,
    "affinity_seen": len(aff),
    # GNU nproc honours OMP_NUM_THREADS / OMP_THREAD_LIMIT: report it both ways
    "nproc_seen": int(
        subprocess.run(
            ["env", "-u", "OMP_NUM_THREADS", "-u", "OMP_THREAD_LIMIT", "nproc"],
            capture_output=True,
            text=True,
        ).stdout.strip()
        or -1
    ),
    "nproc_seen_with_omp_env": int(
        subprocess.run(["nproc"], capture_output=True, text=True).stdout.strip() or -1
    ),
    "os_cpu_count": os.cpu_count(),
    "loadavg_start": os.getloadavg(),
    "memctl": MEMCTL,
    "user_threads_start": user_thread_count(),
    "env": {
        k: os.environ.get(k)
        for k in (
            "BENCH_SCETLIB",
            "BENCH_SCETLIB_BUILD",
            "BENCH_SCETLIB_TF",
            "BENCH_WREMNANTS",
            "BENCH_RABBIT",
            "BENCH_WUMS_FALLBACK",
            "BENCH_SETUP_OPENBLAS_NUM_THREADS",
            "BENCH_SETUP_OMP_NUM_THREADS",
            "SCETLIB_BUILD",
            "OPENBLAS_NUM_THREADS",
            "OMP_NUM_THREADS",
            "MKL_NUM_THREADS",
            "XLA_FLAGS",
            "SCETLIB_HVP_FO_MEMO",
            "TF_NUM_INTRAOP_THREADS",
            "TF_NUM_INTEROP_THREADS",
        )
    },
}
env_rec["busy_start"] = busy_fraction({"cores": cores, "siblings": sorted(sib_all)})
print(
    f"[bench] {args.label}: pinned to {len(cores)} cpus {args.cores} (siblings {len(sib_all)}), "
    f"nproc {env_rec['nproc_seen']}, load {env_rec['loadavg_start']}, busy at start "
    f"{env_rec['busy_start']}",
    flush=True,
)

# --------------------------------------------------------------------------- sampler
samples = []
_stop = threading.Event()


def _sampler():
    while not _stop.wait(args.sample_every):
        try:
            b = busy_fraction({"cores": cores, "siblings": sorted(sib_all)}, dt=1.0)
            samples.append(
                {
                    "t": round(time.time() - T0, 1),
                    "load1": os.getloadavg()[0],
                    "cores_busy": b["cores"]["mean"],
                    "siblings_busy": b["siblings"]["mean"],
                }
            )
        except Exception:
            pass


T0 = time.time()
threading.Thread(target=_sampler, daemon=True).start()

# --------------------------------------------------------------------------- heavy imports
import hashlib  # noqa: E402
import importlib.util  # noqa: E402
import resource  # noqa: E402

import numpy as np  # noqa: E402


def sha256(path, limit=None):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            b = f.read(1 << 22)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def git_info(path):
    if not path:
        return None
    try:
        top = subprocess.run(
            ["git", "-C", path, "rev-parse", "--show-toplevel"],
            capture_output=True,
            text=True,
        ).stdout.strip()
        head = subprocess.run(
            ["git", "-C", path, "rev-parse", "HEAD"], capture_output=True, text=True
        ).stdout.strip()
        br = subprocess.run(
            ["git", "-C", path, "rev-parse", "--abbrev-ref", "HEAD"],
            capture_output=True,
            text=True,
        ).stdout.strip()
        dirty = (
            subprocess.run(
                ["git", "-C", path, "status", "--short", "-uno"],
                capture_output=True,
                text=True,
            )
            .stdout.strip()
            .splitlines()
        )
        return {
            "top": top,
            "head": head,
            "branch": br,
            "n_modified_tracked": len(dirty),
            "modified": dirty[:20],
        }
    except Exception as e:  # pragma: no cover
        return {"error": str(e)}


def status_kb(field):
    with open("/proc/self/status") as f:
        for line in f:
            if line.startswith(field + ":"):
                return int(line.split()[1])
    return -1


def reset_hwm():
    try:
        with open("/proc/self/clear_refs", "w") as f:
            f.write("5")
        return True
    except OSError:
        return False


HWM_RESET_OK = reset_hwm()

import tensorflow as tf  # noqa: E402

rabbit_base = os.environ.get("RABBIT_BASE")
spec = importlib.util.spec_from_file_location(
    "rabbit_fit_cli", os.path.join(rabbit_base, "bin", "rabbit_fit.py")
)
rf = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rf)
from rabbit import fitter as rfitter  # noqa: E402
from rabbit import inputdata  # noqa: E402
from rabbit.constraints import helpers as ch  # noqa: E402
from rabbit.mappings import helpers as mh  # noqa: E402
from rabbit.param_models import helpers as ph  # noqa: E402
from rabbit.regularization import helpers as rh  # noqa: E402

PM = "wremnants.postprocessing.scetlib_ad.SCETlibADParamModel"
conf = args.conf or (args.cache[: -len(".npz")] + ".conf")
pm_tokens = [t for t in args.pm_args.split() if t]
if any(t.startswith("threads=") for t in pm_tokens):
    raise SystemExit(
        "give the SCETlib thread count with --threads, not a threads= token"
    )
if args.pm_drop:
    from wremnants.postprocessing.scetlib_ad import params as adp

    if any(t.startswith("fit_params=") for t in pm_tokens):
        raise SystemExit("--pm-drop and a fit_params= token are exclusive")
    drop = set(s for s in args.pm_drop.split(",") if s)
    with np.load(args.cache, allow_pickle=False) as _z:
        _avail = [adp.rabbit_name(str(n)) for n in _z["names"]]
    unknown = drop - set(_avail)
    if unknown:
        raise SystemExit(f"--pm-drop names not in the cache: {sorted(unknown)}")
    pm_tokens.append(
        "fit_params="
        + ",".join(n for n in _avail if n not in adp.DEFAULT_FROZEN and n not in drop)
    )
pm_tokens = [
    f"cache={args.cache}",
    f"conf={conf}",
    f"threads={args.threads}",
] + pm_tokens
argv = (
    [args.card, "--jitCompile", "off", "--paramModel", PM]
    + pm_tokens
    + args.rabbit_args.split()
)
rargs = rf.make_parser().parse_args(argv)


class Meter:
    def __init__(self):
        self.records = []
        self.C = {
            "hvp_req": 0,
            "hvp_req_zero": 0,
            "hvp_exec": 0,
            "lg_calls": 0,
            "lg_replays": 0,
        }

    def snap(self):
        return dict(self.C)

    def __call__(self, kind, fn, warm=False, **extra):
        HWM = reset_hwm()
        c0 = self.snap()
        ru0 = resource.getrusage(resource.RUSAGE_SELF)
        k0 = perf_read()
        p0, w0 = time.process_time(), time.perf_counter()
        out = fn()
        w1, p1 = time.perf_counter(), time.process_time()
        k1 = perf_read()
        ru1 = resource.getrusage(resource.RUSAGE_SELF)
        c1 = self.snap()
        wall, cpu = w1 - w0, p1 - p0
        rec = {
            "kind": kind,
            "warmup": bool(warm),
            "wall_s": wall,
            "cpu_s": cpu,
            "cpu_user_s": ru1.ru_utime - ru0.ru_utime,
            "cpu_sys_s": ru1.ru_stime - ru0.ru_stime,
            "cpu_per_wall": cpu / wall if wall > 0 else None,
            "peak_rss_call_GB": (status_kb("VmHWM") / 2**20) if HWM else None,
            "rss_after_GB": status_kb("VmRSS") / 2**20,
            "ctx_invol": ru1.ru_nivcsw - ru0.ru_nivcsw,
            "thp_GB": mem_state(numa=False).get("AnonHugePages_GB"),
            "gcycles": (k1["cycles"] - k0["cycles"]) / 1e9,
            "ginstr": (k1["instructions"] - k0["instructions"]) / 1e9,
            "ghz_eff": (
                ((k1["cycles"] - k0["cycles"]) / 1e9 / (ru1.ru_utime - ru0.ru_utime))
                if ru1.ru_utime > ru0.ru_utime
                else None
            ),
            "t_since_start_s": round(w0 - PERF0, 1),
        }
        rec.update({k: c1[k] - c0[k] for k in c1})
        rec.update(extra)
        self.records.append(rec)
        tag = "warm " if warm else ""
        print(
            f"[bench] {tag}{kind:10s} wall {wall:9.3f} s  cpu {cpu:10.2f} s  Gcyc {rec['gcycles']:10.1f}  "
            f"Ginstr {rec['ginstr']:10.1f}  GHz {rec['ghz_eff'] or 0:4.2f}  cpu/wall "
            f"{rec['cpu_per_wall'] or 0:6.1f}  hvp req/exec {rec['hvp_req']}/{rec['hvp_exec']}  "
            f"lg replays {rec['lg_replays']}  peak {rec['peak_rss_call_GB'] or -1:.2f} GB",
            flush=True,
        )
        return out


M = Meter()
PERF0 = time.perf_counter()


def build():
    indata = inputdata.FitInputData(rargs.filename, rargs.pseudoData, host_memory=False)
    pm = ph.load_models(rargs.paramModel, indata, **vars(rargs))
    ft = rfitter.make_fitter(
        indata,
        pm,
        rargs,
        do_blinding=False,
        globalImpactsFromJVP=not rargs.globalImpactsDisableJVP,
    )
    # as rabbit_fit.main: regularizers and constraints change the loss, so set them before tracing
    ft.tau.assign(rargs.regularizationStrength)
    ft.regularizers = [
        rh.load_regularizer(
            m[0], mh.load_mapping(m[1], indata, *m[2:]), dtype=indata.dtype
        )
        for m in rargs.regularization
    ]
    ft.constraints = [
        ch.load_constraints(c[0], indata, *c[1:]) for c in rargs.constraints
    ]
    # 261217-percall-timings: as rabbit_fit.main before the fit, defaultassign() arms the regularizers
    # (LatticeCSTerm) against the parameter layout; without it _compute_lpenalty refuses.
    ft.defaultassign()
    return indata, pm, ft


indata, pm, ft = M("setup", build)
env_rec["mem_state_after_setup"] = mem_state()
print(f"[bench] memory after setup: {env_rec['mem_state_after_setup']}", flush=True)

# the SCETlib function the param model's prediction is built on
core = getattr(pm, "core", None)
if core is None:
    raise SystemExit(
        "param model has no .core (composite model?): the counters need the SCETlib backend"
    )
fn = core.tf_fn

# ---- counters: instance-level wrappers, numbers unchanged
_orig_hvp, _orig_memo, _orig_vj = fn.hvp, fn._hvp_memo, fn.values_and_jacobian


def _hvp(p, v):
    if np.asarray(v).any():
        M.C["hvp_exec"] += 1
    return _orig_hvp(p, v)


def _memo(p, v):
    if np.asarray(v).any():
        M.C["hvp_req"] += 1
    else:
        M.C["hvp_req_zero"] += 1
    return _orig_memo(p, v)


def _vj(params):
    key = np.ascontiguousarray(params, dtype=np.float64).tobytes()
    miss = getattr(fn, "_cache_key", None) != key
    out = _orig_vj(params)
    M.C["lg_calls"] += 1
    if miss:
        M.C["lg_replays"] += 1
    return out


fn.hvp, fn._hvp_memo, fn.values_and_jacobian = _hvp, _memo, _vj

import scetlib_qT  # noqa: E402
import scetlib_tf  # noqa: E402
import wremnants  # noqa: E402

so = getattr(scetlib_qT, "__file__", None)
prov = {
    "scetlib_tf": {
        "file": os.path.realpath(scetlib_tf.__file__),
        "sha256": sha256(os.path.realpath(scetlib_tf.__file__)),
    },
    "scetlib_qT": {
        "file": so,
        "sha256": sha256(so) if so else None,
        "mtime": time.ctime(os.path.getmtime(so)) if so else None,
    },
    "scetlib_tree": git_info(os.environ.get("BENCH_SCETLIB")),
    "wremnants": {
        "file": wremnants.__file__,
        "git": git_info(os.path.dirname(wremnants.__file__)),
    },
    "rabbit": {"base": rabbit_base, "git": git_info(rabbit_base)},
    "tf": tf.__version__,
    "tf_threads": {
        "intra": tf.config.threading.get_intra_op_parallelism_threads(),
        "inter": tf.config.threading.get_inter_op_parallelism_threads(),
    },
    "hwm_reset_ok": HWM_RESET_OK,
}
model = {
    "n_bins_cache": int(core.n_bins),
    "n_params_cache": int(core.n_params),
    "n_params_model": int(pm.nparams),
    "npar_fit": int(ft.x.shape[0]),
    "n_fit_bins": int(indata.nbins),
    "hvp_mode": getattr(fn, "_hvp_mode", None),
    "rabbit_hvp_method": getattr(ft, "_hvp_mode", None),
    "hessian_from_hvp": bool(getattr(ft, "hessian_from_hvp", False)),
    "params_model": [p.decode() if isinstance(p, bytes) else str(p) for p in pm.params],
}
print(
    f"[bench] model: {json.dumps({k: v for k, v in model.items() if k != 'params_model'})}",
    flush=True,
)
print(
    f"[bench] scetlib_tf = {prov['scetlib_tf']['file']}  scetlib_qT = {so}", flush=True
)

# --------------------------------------------------------------------------- Gauss-Newton switch
# Keep a reference to the entered context: an unreferenced @contextmanager generator is
# closed by the garbage collector, which runs its `finally` and silently restores the switch.
_SO_CTX = None
if args.second_order == "off":
    if hasattr(core, "second_order"):  # WRemnants #806 (installs the switch if needed)
        _SO_CTX = core.second_order(False)
    elif hasattr(fn, "second_order"):  # SCETlib !47
        _SO_CTX = fn.second_order(False)
    else:
        raise SystemExit(
            "--second-order off: this variant has no second-order switch (!47 / #806)"
        )
    _SO_CTX.__enter__()
    if getattr(fn, "second_order_enabled", True):
        raise SystemExit(
            "--second-order off did not take effect on the SCETlib function"
        )
model["second_order"] = args.second_order

# --------------------------------------------------------------------------- points
x0 = ft.x.numpy().copy()
npar, npm = x0.size, int(pm.nparams)
rng_master = np.random.default_rng(args.seed)


def point(k):
    """Deterministic point k (same for every variant given the same seed and model)."""
    x = x0.copy()
    if args.point_mode == "nudge":
        x[k % npm] += 1e-9 * (1 + k // npm)
    else:
        r = np.random.default_rng([args.seed, 1, k])
        x[:npm] += args.step * r.standard_normal(npm)
    return x


def direction(k, j):
    r = np.random.default_rng([args.seed, 2, k, j])
    d = r.standard_normal(npar)
    return d / np.linalg.norm(d)


def goto(x):
    ft.x.assign(tf.constant(x, dtype=ft.x.dtype))


def lg():
    v, g = ft.loss_val_grad()
    return float(v.numpy()), g.numpy()


def hvp(d):
    v, g, h = ft.loss_val_grad_hessp(tf.constant(d, dtype=ft.x.dtype))
    return h.numpy()


def hess(profile=True):
    v, g, H = ft.loss_val_grad_hess(profile=profile)
    return np.asarray(H)


numbers = {}  # first measured outputs, for cross-variant agreement checks


def keep(name, arr):
    if name not in numbers:
        numbers[name] = np.array(arr, dtype=np.float64)


# --------------------------------------------------------------------------- lg / hvp
if "lg" not in skip or "hvp" not in skip:
    for r in range(-args.warmup, args.reps):
        warm = r < 0
        k = r + args.warmup  # point index 0.. (warm-ups use the first ones)
        goto(point(k))
        val, g = M("lg", lg, warm=warm, point=k)
        if not np.isfinite(val):
            raise SystemExit(f"non-finite loss at point {k}: lower --step")
        if not warm:
            keep(f"lg_val_p{k}", [val]), keep(f"lg_grad_p{k}", g)
        if "hvp" in skip:
            continue
        for j in range(args.hvp_per_point):
            h = M(
                "hvp_first" if j == 0 else "hvp_next",
                lambda: hvp(direction(k, j)),
                warm=warm,
                point=k,
            )
            if not warm and j < 2:
                keep(f"hvp_p{k}_d{j}", h)

# --------------------------------------------------------------------------- dense Hessian
if "hess" not in skip:
    prof = [c.upper() == "T" for c in args.hess_profiles if c.upper() in "TF"] or [True]
    for r in range(-args.hess_warmup, args.hess_reps):
        warm = r < 0
        k = 1000 + r + args.hess_warmup
        goto(point(k))
        M("lg", lg, warm=True, point=k, note="pre-Hessian lg (excluded)")
        # a warm-up point takes ONE dense Hessian (traces the jacobian graph); measured points
        # take --hess-repeat (the post-fit pattern)
        for i in range(1 if warm else args.hess_repeat):
            pf = prof[i % len(prof)]
            H = M(f"hess_{i + 1}", lambda: hess(pf), warm=warm, point=k, profile=pf)
            if not warm and i == 0:
                keep(f"hess_p{k}_pmblock", H[:npm, :npm])

# --------------------------------------------------------------------------- call sequence
seq = None
if "seq" not in skip and args.seq_iters > 0:
    c_start = M.snap()
    ws, ps = time.perf_counter(), time.process_time()
    x = point(2000)
    n_hessp = n_lg = 0
    for it in range(args.seq_iters):
        goto(x)
        M("lg", lg, warm=True, point=f"seq{it}", note="sequence")
        n_lg += 1
        dirs = [direction(2000 + it, j) for j in range(args.seq_cg)]
        for d in dirs:
            M("hvp_seq", lambda: hvp(d), warm=True, point=f"seq{it}")
            n_hessp += 1
        trial = x + 0.5 * args.step * np.random.default_rng(
            [args.seed, 3, it]
        ).standard_normal(npar) * (np.arange(npar) < npm)
        goto(trial)
        M("lg", lg, warm=True, point=f"seq{it}_trial", note="sequence trial")
        n_lg += 1
        if args.seq_reject_every and (it + 1) % args.seq_reject_every == 0:
            # rejected: back to x, the subproblem is re-solved with a smaller radius; CG restarts
            # from the same gradient and Hessian, so its first directions repeat exactly
            goto(x)
            for d in dirs[: max(1, args.seq_cg // 2)]:
                M("hvp_seq", lambda: hvp(d), warm=True, point=f"seq{it}_rej")
                n_hessp += 1
            trial = x + 0.5 * (trial - x)
            goto(trial)
            M(
                "lg",
                lg,
                warm=True,
                point=f"seq{it}_trial2",
                note="sequence trial after rejection",
            )
            n_lg += 1
        x = trial
    goto(x)
    M("lg", lg, warm=True, point="seq_post", note="sequence post-fit")
    n_lg += 1
    for i in range(args.seq_hess):
        M(f"hess_seq_{i + 1}", lambda: hess(True), warm=True, point="seq_post")
    c_end = M.snap()
    seq = {
        "iters": args.seq_iters,
        "cg": args.seq_cg,
        "reject_every": args.seq_reject_every,
        "post_fit_hessians": args.seq_hess,
        "hessp_calls": n_hessp,
        "lg_calls_scripted": n_lg,
        "wall_s": time.perf_counter() - ws,
        "cpu_s": time.process_time() - ps,
    }
    seq.update({k: c_end[k] - c_start[k] for k in c_end})
    print(f"[bench] SEQUENCE: {json.dumps(seq)}", flush=True)

# --------------------------------------------------------------------------- summary
_stop.set()


def stats(v):
    v = np.asarray(v, dtype=float)
    if v.size == 0:
        return None
    med = float(np.median(v))
    return {
        "n": int(v.size),
        "median": med,
        "min": float(v.min()),
        "max": float(v.max()),
        "mean": float(v.mean()),
        "std": float(v.std(ddof=1)) if v.size > 1 else 0.0,
        "mad": float(np.median(np.abs(v - med))),
        "spread_rel": float((v.max() - v.min()) / med) if med > 0 else None,
    }


summary = {}
for kind in sorted(set(r["kind"] for r in M.records)):
    rs = [r for r in M.records if r["kind"] == kind and not r["warmup"]]
    if not rs:
        continue
    summary[kind] = {
        "wall_s": stats([r["wall_s"] for r in rs]),
        "cpu_s": stats([r["cpu_s"] for r in rs]),
        "gcycles": stats([r["gcycles"] for r in rs]),
        "ginstr": stats([r["ginstr"] for r in rs]),
        "ghz_eff": stats([r["ghz_eff"] for r in rs if r["ghz_eff"]]),
        "thp_GB": stats([r["thp_GB"] for r in rs if r["thp_GB"] is not None]),
        "cpu_per_wall": stats([r["cpu_per_wall"] for r in rs if r["cpu_per_wall"]]),
        "peak_rss_call_GB": max((r["peak_rss_call_GB"] or 0) for r in rs),
        "hvp_exec_per_call": stats([r["hvp_exec"] for r in rs]),
        "hvp_req_per_call": stats([r["hvp_req"] for r in rs]),
        "lg_replays_per_call": stats([r["lg_replays"] for r in rs]),
    }

env_rec["loadavg_end"] = os.getloadavg()
env_rec["mem_state_end"] = mem_state()
env_rec["user_threads_end"] = user_thread_count()
env_rec["busy_end"] = busy_fraction({"cores": cores, "siblings": sorted(sib_all)})
env_rec["end"] = time.strftime("%Y-%m-%d %H:%M:%S")
env_rec["peak_rss_process_GB"] = (
    resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 2**20
)
env_rec["sampler"] = samples

if M.C["hvp_exec"] and not M.C["hvp_req"]:
    print(
        "[bench] WARNING: HVPs executed but none requested through _hvp_memo -- the counting wrapper "
        "is not on this variant's call path; the req/exec counts are not meaningful",
        flush=True,
    )

os.makedirs(args.out, exist_ok=True)
stem = os.path.join(
    args.out,
    f"{args.label}_{time.strftime('%y%m%d_%H%M%S')}" + ("_DEBUG" if args.debug else ""),
)
res = {
    "schema": "percall_bench/1",
    "env": env_rec,
    "provenance": prov,
    "model": model,
    "options": vars(args),
    "rabbit_argv": argv,
    "summary": summary,
    "sequence": seq,
    "records": M.records,
    "numbers_npz": stem + "_numbers.npz",
}
with open(stem + ".json", "w") as f:
    json.dump(res, f, indent=1, default=str)
np.savez(stem + "_numbers.npz", **numbers)
try:
    os.remove(registry_file)
except OSError:
    pass

print(f"[bench] wrote {stem}.json", flush=True)
print(
    f"[bench] {'DEBUG RUN -- not a benchmark result' if args.debug else 'benchmark run'}: "
    f"{len(cores)} cores, threads {args.threads}, load {env_rec['loadavg_start']} -> {env_rec['loadavg_end']}, "
    f"peak RSS {env_rec['peak_rss_process_GB']:.2f} GB",
    flush=True,
)
for kind, s in summary.items():
    w, c = s["wall_s"], s["cpu_s"]
    print(
        f"[bench]   {kind:10s} n={w['n']}  wall {w['median']:9.3f} s [{w['min']:.3f}, {w['max']:.3f}]  "
        f"cpu {c['median']:10.2f} s  hvp exec/call {s['hvp_exec_per_call']['median']:.0f}  "
        f"peak {s['peak_rss_call_GB']:.2f} GB",
        flush=True,
    )
