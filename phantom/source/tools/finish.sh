#!/usr/bin/env bash
# From painted model to checked deliveries: rig, animate, export, then every remaining test side by side.
cd "$(dirname "$0")/../.." || exit 1
B="${BLENDER:-C:/Program Files/Blender Foundation/Blender 5.0/blender.exe}"; L=work/log; mkdir -p "$L"
bl() { "$B" --background --factory-startup --python-exit-code 3 --python "$@"; }
for s in rig animate export; do bl source/blender/$s.py > $L/$s.log 2>&1 || { echo "FAILED: $s"; tail -n 12 $L/$s.log; exit 1; }; echo "$s ok, ${SECONDS}s"; done
P=(); N=()
run() { local n=$1; shift; "$@" > "$L/$n.log" 2>&1 & P+=($!); N+=("$n"); }
run verify-glb bl source/blender/verify.py -- glb; run verify-fbx bl source/blender/verify.py -- fbx; run test-rig bl source/tests/test_rig.py
run test-poses-1 bl source/tests/test_poses.py -- neutral wave fist knee_bend; run test-poses-2 bl source/tests/test_poses.py -- walk wings_folded wings_flared; run test-poses-3 bl source/tests/test_poses.py -- hover boost; run test-clips-ground bl source/tests/test_poses.py -- clips-ground; run test-clips-air bl source/tests/test_poses.py -- clips-air
bad=0; for i in "${!P[@]}"; do if wait "${P[$i]}"; then echo "${N[$i]} pass"; else echo "${N[$i]} FAILED"; grep "Error\|contacts: [1-9]\|~" "$L/${N[$i]}.log" | head -8; bad=1; fi; done; echo "${SECONDS}s"; exit $bad
