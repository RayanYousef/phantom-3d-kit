#!/usr/bin/env bash
# All texture steps. Painting runs one set at a time to keep memory low: bash source/tools/texture.sh [ao samples] [paint]
# "paint" keeps the last unwrap and bake and starts at the painting.
cd "$(dirname "$0")/../.." || exit 1
B="${BLENDER:-C:/Program Files/Blender Foundation/Blender 5.0/blender.exe}"; N="${1:-48}"; L=work/log; mkdir -p "$L"
bl() { "$B" --background --factory-startup --python-exit-code 3 --python "$@"; }
all() { local bad=0 p; for p in "$@"; do wait "$p" || bad=1; done; [ $bad = 0 ] || { echo "FAILED: $STEP"; tail -n 12 "$L"/$STEP*.log; exit 1; }; echo "$STEP ok, ${SECONDS}s"; }
if [ "$2" != paint ]; then
  STEP=unwrap; bl source/blender/unwrap.py > $L/unwrap.log 2>&1 & all $!
  STEP=bake; for s in torso arms legs wings; do bl source/blender/bake.py -- $s "$N" || exit 1; done > $L/bake.log 2>&1 & all $!
fi
STEP=paint; python source/blender/paint.py > $L/paint.log 2>&1 & all $!
STEP=materials; bl source/blender/materials.py > $L/materials.log 2>&1 & all $!
STEP=test; bl source/tests/test_textures.py > $L/test.log 2>&1 & all $!
grep -h "cover\|PASS" $L/test.log
