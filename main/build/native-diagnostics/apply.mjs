import { readFileSync, writeFileSync, copyFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { fileURLToPath } from 'node:url';
const root = new URL('../../', import.meta.url);
const addon = new URL('node_modules/uiohook-napi/src/lib/addon.c', root);
const pkg = JSON.parse(readFileSync(new URL('node_modules/uiohook-napi/package.json', root)));
if (pkg.version !== '1.5.4') throw new Error('Diagnostic patch requires uiohook-napi 1.5.4');
let source = readFileSync(addon, 'utf8');
const original = 'NAPI_FATAL_IF_FAILED(status, "uiohook_to_js_event", "napi_define_properties");';
const marker = '#include "exiled_diagnostics.h"';
if (!source.includes(marker)) {
  if (createHash('sha256').update(source).digest('hex') !== 'e8fbce3d54ecb92cd908832b2c12b5aa2625c62af7566e6f2b01fe3599f63a47') throw new Error('Unexpected upstream addon checksum');
  if (source.split(original).length !== 4) throw new Error('Unexpected addon layout');
  source = source.replace('#include "uiohook_worker.h"', '#include "uiohook_worker.h"\n' + marker);
  for (const category of ['keyboard', 'mouse', 'wheel']) {
    source = source.replace(original,
      `if (status != napi_ok) exiled_napi_failure(env, status, "${category}", is_worker_running);`);
  }
  writeFileSync(addon, source);
} else if (createHash('sha256').update(source).digest('hex') !== '40344d5fc418ab7b9dd07a9db9a76615630f9c8f80721a75aca86d3eca599795') {
  throw new Error('Previously patched addon was modified; refusing to overwrite it');
}
copyFileSync(new URL('diagnostics.h', import.meta.url), new URL('node_modules/uiohook-napi/src/lib/exiled_diagnostics.h', root));
console.log('Applied exiled-native-diag-v1:', fileURLToPath(addon), createHash('sha256').update(source).digest('hex'));
