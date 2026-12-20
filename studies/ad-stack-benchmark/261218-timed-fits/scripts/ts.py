#!/usr/bin/env python3
# Prefix every stdin line with the epoch time (s, ms resolution); used to place rabbit's [timing] lines in time.
import sys, time

for line in sys.stdin:
    sys.stdout.write(f"{time.time():.3f} {line}")
    sys.stdout.flush()
