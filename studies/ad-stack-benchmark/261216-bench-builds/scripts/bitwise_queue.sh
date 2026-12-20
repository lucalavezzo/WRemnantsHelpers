#!/bin/bash
# Sequential bitwise runs: each line "<V> <tag> <ovl> [ENV=..]"
D=$(cd "$(dirname "$0")" && pwd)
while read -r V TAG OVL EXTRA; do
    [ -z "$V" ] && continue
    "$D/run_bitwise.sh" "$V" "$TAG" "$OVL" $EXTRA && echo "[$(date -Is)] $TAG ok" || echo "[$(date -Is)] $TAG FAILED"
done
