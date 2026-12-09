#!/usr/bin/env bash
set -euo pipefail
root=$(cd "$(dirname "$0")/../.." && pwd)
cd "$root"
[[ $(node -p 'process.versions.node.split(".")[0]') == 24 ]] || { echo 'Select Node 24 before building' >&2; exit 1; }
# Build in a disposable copy. Preserve the working tree and record all inputs.
mkdir -p "$root/dist"
stage=$(mktemp -d "$root/dist/arch-build.XXXXXX")
tar --exclude=.git --exclude=node_modules --exclude=dist --exclude=__pycache__ \
  -czf "$stage/source.tar.gz" -C "$root" .
mkdir "$stage/source"
tar -xzf "$stage/source.tar.gz" -C "$stage/source"
cd "$stage/source/renderer"
npm ci --no-audit --no-fund
npm run make-index-files
npm run lint
npm run build
npm test -- --run
cd ../main
npm ci --no-audit --no-fund
npm run build:native-diagnostics
npm run test:diagnostics
npm run test:lifecycle
npm run lint
npm run build
npm run package -- --linux --dir --publish never \
  --config.productName=exiled-exchange-2-omarchy \
  --config.executableName=exiled-exchange-2-omarchy \
  --config.appId=com.fabiopbarbieri.exiled-exchange-2-omarchy
if [[ -n "${EXILED_XVFB:-}" ]]; then
  bash tests/test-electron-shutdown.sh "$PWD" "$stage/shutdown-tests"
fi
cd "$stage/source"
python3 packaging/arch/test-launcher.py
bash packaging/arch/assemble.sh "$stage" "$root"
