#!/bin/bash
# One build at a time (node is shared): build + fast ctest for each variant, in order.
D=$(cd "$(dirname "$0")" && pwd)
for V in ${VARIANTS:-F M P H MPH}; do
    "$D/build_variant.sh" "$V" build && "$D/build_variant.sh" "$V" ctest
done
echo "[$(date -Is)] build_all done"
