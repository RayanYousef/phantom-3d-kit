#!/usr/bin/env bash
# The kit from the Teardown skill, with this model's folders: teardown.sh build phantom-film | teardown.sh capture phantom-film --stills beats ...
cd "$(dirname "$0")/../.." || exit 1
K="$TEARDOWN_KIT"; for d in ../teardown-kit ../.claude/skills/teardown; do [ -n "$K" ] || { [ -d "$d/node_modules" ] && K="$(cd "$d" && (pwd -W 2>/dev/null || pwd))"; }; done; [ -n "$K" ] || { echo "Teardown kit not found, see the readme"; exit 1; }
export TEARDOWN_OUT="$PWD/teardown/out"; c="$LOCALAPPDATA/ms-playwright/chromium-1248/chrome-win64/chrome.exe"; [ -n "$CHROMIUM" ] || { [ -f "$c" ] && export CHROMIUM="$(cygpath -m "$c")"; }
c=$1; n=$2; shift 2
case $c in build) node "$K/sims/build.mjs" "./teardown/$n";; capture) node "$K/sims/capture.mjs" "$n" "$@";; score) python "$K/run_sfx.py" "$n" "$@";; sheet) node "$K/sheet.mjs" "$n" "$@";; esac
