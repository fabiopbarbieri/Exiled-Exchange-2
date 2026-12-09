#!/usr/bin/env bash
set -euo pipefail
# Run from any checkout against a built main/ tree. Input never reaches the user's display.
built=$(realpath "${1:?built main directory required}")
tests=$(cd "$(dirname "$0")" && pwd)
logs=$(realpath -m "${2:?log output directory required}")
xvfb=${EXILED_XVFB:-Xvfb}
scratch=$(mktemp -d)
xpid=
cleanup() {
  if [[ -n "$xpid" ]]; then kill "$xpid" 2>/dev/null || true; wait "$xpid" 2>/dev/null || true; fi
  rm -rf "$scratch"
}
trap cleanup EXIT
mkdir -p "$logs"
# Avoid displayfd auto-selection: it can reuse the desktop's display number
# when its socket is not visible in the runner's namespace.
for ((i=0; i<100; i++)); do
  display_number=$((100 + RANDOM % 900))
  if [[ ! -e "/tmp/.X${display_number}-lock" && ! -e "/tmp/.X11-unix/X${display_number}" && ! -e "/tmp/.X11-unix/X${display_number}_" ]]; then
    break
  fi
done
[[ $i -lt 100 ]]
"$xvfb" ":$display_number" -screen 0 1024x768x24 -nolisten tcp -ac >"$logs/xvfb.log" 2>&1 &
xpid=$!
for ((i=0; i<100; i++)); do
  kill -0 "$xpid"
  [[ ! -S "/tmp/.X11-unix/X${display_number}" ]] || break
  sleep 0.1
done
[[ -S "/tmp/.X11-unix/X${display_number}" ]]
export DISPLAY=":$display_number"
export EXILED_TEST_DISPLAY="$DISPLAY"
export EXILED_INPUT_SCRIPT="$tests/inject-x11-events.py"
export EXILED_HOOK_PACKAGE="$built/dist/linux-unpacked/resources/app.asar.unpacked/node_modules/uiohook-napi/package.json"
export EXILED_APP_ASAR="$built/dist/linux-unpacked/resources/app.asar"
unset ELECTRON_RUN_AS_NODE
runtime="$built/node_modules/electron/dist/electron"
"$built/node_modules/.bin/esbuild" "$tests/electron-hook-lifecycle.mjs" --bundle --platform=node --external:electron --format=cjs --outfile="$scratch/lifecycle.cjs"
timeout 30s "$runtime" "$scratch/lifecycle.cjs" --ozone-platform=x11 --user-data-dir="$scratch/hook-profile" >"$logs/native-queue.log" 2>&1
for ((i=0; i<5; i++)); do
  timeout 20s "$runtime" "$tests/electron-app-shutdown.cjs" --ozone-platform=x11 --no-updates --user-data-dir="$scratch/app-$i" >"$logs/tray-$i.log" 2>&1
done
EXILED_EARLY_QUIT=1 timeout 20s "$runtime" "$tests/electron-app-shutdown.cjs" --ozone-platform=x11 --no-updates --user-data-dir="$scratch/early" >"$logs/early.log" 2>&1
python3 - "$logs" <<'PY'
import json
from pathlib import Path
import sys
root = Path(sys.argv[1])
for name, count in [('native-queue.log', 10), ('early.log', 1)] + [(f'tray-{i}.log', 1) for i in range(5)]:
    lines = (root / name).read_text()
    records = [json.loads(line) for line in lines.splitlines() if line.startswith('{')]
    assert sum(record.get('result') == 'passed' for record in records) == count, name
    assert 'FATAL ERROR' not in lines and 'AssertionError' not in lines, name
PY
echo "Electron shutdown tests passed; logs: $logs"
