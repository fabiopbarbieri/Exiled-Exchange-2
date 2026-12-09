#!/usr/bin/env bash
set -euo pipefail
# Input: a built source checkout, output directory, original Git checkout.
root=$(cd "$(dirname "$0")/../.." && pwd)
stage=$(realpath "${1:?output directory required}")
origin=$(realpath "${2:-$root}")
cd "$root"
app=main/dist/linux-unpacked
native="$app/resources/app.asar.unpacked/node_modules/uiohook-napi/prebuilds/linux-x64/node.napi.node"
python3 - "$native" <<'PY'
from pathlib import Path
import sys
assert b'exiled-native-diag-v1' in Path(sys.argv[1]).read_bytes(), 'Packaged addon is not instrumented'
PY
[[ ! -e "$stage/payload" ]] || { echo "Output payload already exists; use a fresh output directory" >&2; exit 1; }
mkdir -p "$stage/payload"
cp -a "$app" "$stage/payload/app"
cp packaging/arch/{launcher.py,exiled-exchange-2-omarchy,exiled-exchange-2-omarchy.desktop} "$stage/payload/"
cp main/build/icons/256x256.png "$stage/payload/icon.png"
cp LICENSE "$stage/payload/"
{
  git -C "$origin" rev-parse HEAD
  git -C "$origin" status --short
  node --version
  npm --version
  echo exiled-native-diag-v1
  sha256sum main/package-lock.json renderer/package-lock.json "$native"
  [[ ! -f "$stage/source.tar.gz" ]] || sha256sum "$stage/source.tar.gz"
} > "$stage/payload/provenance.txt"
tar -czf "$stage/payload.tar.gz" -C "$stage" payload
checksum=$(sha256sum "$stage/payload.tar.gz" | cut -d ' ' -f1)
sed "s/PAYLOAD_SHA256/$checksum/" packaging/arch/PKGBUILD > "$stage/PKGBUILD"
cd "$stage"
makepkg --nodeps --noconfirm
