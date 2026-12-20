#!/usr/bin/env python3
# thp_off_exec.py <cmd...>: prctl(PR_SET_THP_DISABLE) (inherited by children, kept across execve), then exec <cmd>.
# Same switch as 261217-percall-timings' --thp off.
import ctypes, os, sys

libc = ctypes.CDLL(None, use_errno=True)
if libc.prctl(41, 1, 0, 0, 0) != 0:
    sys.exit(f"prctl(PR_SET_THP_DISABLE) failed: errno {ctypes.get_errno()}")
print(f"[thp_off_exec] PR_GET_THP_DISABLE={libc.prctl(42, 0, 0, 0, 0)}", flush=True)
os.execvp(sys.argv[1], sys.argv[1:])
