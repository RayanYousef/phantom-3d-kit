#!/usr/bin/env bash
# Repaint some sets and put them on the model for a look: bash quick.sh torso arms ...
cd "$(dirname "$0")/../.." || exit 1
B="${BLENDER:-C:/Program Files/Blender Foundation/Blender 5.0/blender.exe}"; mkdir -p work/log
[ $# = 0 ] || python source/blender/paint.py "$@" > work/log/paint-q.log 2>&1 || { tail -5 work/log/paint-q.log; exit 1; }
"$B" --background --factory-startup --python-exit-code 3 --python source/blender/materials.py > work/log/materials.log 2>&1 || { tail -5 work/log/materials.log; exit 1; }
echo "${SECONDS}s"
