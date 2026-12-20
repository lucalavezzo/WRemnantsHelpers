# 261218-timed-fits instrumentation shim (no repo code change; numbers unchanged).
# 1) v69 environment workaround: XRootD must load before TensorFlow (261216-chain-prep).
# 2) If BENCH_COUNT_FILE is set: when `scetlib_tf` is imported, wrap (class level) the SCETlib entry points to log
#    one timestamped line per call into that file:
#       lg_replay / lg_hit  ScetlibCachedXsecTF.values_and_jacobian at a new / the cached point
#       hvp_req / hvp_req0  _XsecTFBase._hvp_memo with a non-zero / zero direction (what rabbit asked for)
#       hvp_exec            ScetlibCachedXsecTF.hvp with a non-zero direction (a real SCETlib sweep)
#    Same counting rules as 261217-percall-timings/scripts/percall_bench.py. GN (second order off) bypasses
#    _hvp_memo entirely, so a GN minimisation logs no hvp_req.
try:
    import XRootD.client  # noqa: F401
except Exception:
    pass

import os
import sys
import time

_CF = os.environ.get("BENCH_COUNT_FILE")
if _CF:
    _fh = open(_CF, "a", buffering=1)

    def _rec(kind):
        _fh.write(f"{time.time():.3f} {kind}\n")

    def _patch(mod):
        import numpy as np

        C = mod.ScetlibCachedXsecTF
        B = mod._XsecTFBase
        o_hvp, o_vj, o_memo = C.hvp, C.values_and_jacobian, B._hvp_memo

        def hvp(self, params, v):
            if np.asarray(v).any():
                _rec("hvp_exec")
            return o_hvp(self, params, v)

        def values_and_jacobian(self, params):
            key = np.ascontiguousarray(params, dtype=np.float64).tobytes()
            _rec("lg_replay" if getattr(self, "_cache_key", None) != key else "lg_hit")
            return o_vj(self, params)

        def _hvp_memo(self, p, v):
            _rec("hvp_req" if np.asarray(v).any() else "hvp_req0")
            return o_memo(self, p, v)

        C.hvp, C.values_and_jacobian, B._hvp_memo = hvp, values_and_jacobian, _hvp_memo
        _rec(f"patched {mod.__file__}")

    import importlib.abc
    import importlib.util

    class _Finder(importlib.abc.MetaPathFinder):
        def find_spec(self, name, path, target=None):
            if name != "scetlib_tf":
                return None
            sys.meta_path.remove(self)
            spec = importlib.util.find_spec(name)
            if spec is None or spec.loader is None:
                return spec
            orig = spec.loader.exec_module

            def exec_module(module):
                orig(module)
                _patch(module)

            spec.loader.exec_module = exec_module
            return spec

    sys.meta_path.insert(0, _Finder())
