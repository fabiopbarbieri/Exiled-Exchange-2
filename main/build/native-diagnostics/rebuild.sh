#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
node build/native-diagnostics/apply.mjs
# N-API is ABI-stable. Build against the selected Node headers; verify under Electron too.
node node_modules/node-gyp/bin/node-gyp.js rebuild \
  --directory=node_modules/uiohook-napi --nodedir="$(dirname "$(dirname "$(command -v node)")")"
cp node_modules/uiohook-napi/build/Release/uiohook_napi.node \
   node_modules/uiohook-napi/prebuilds/linux-x64/node.napi.node
node -e 'const fs=require("fs"); const p="node_modules/uiohook-napi/prebuilds/linux-x64/node.napi.node"; if(!fs.readFileSync(p).includes(Buffer.from("exiled-native-diag-v1"))) process.exit(1); console.log("Instrumented native module verified")'
