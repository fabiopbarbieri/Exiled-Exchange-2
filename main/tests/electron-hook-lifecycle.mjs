// Bundle with esbuild (external: electron), run with Electron on a private Xvfb.
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { createRequire } from 'node:module';
import { app } from 'electron';
import { HookLifecycle } from '../src/HookLifecycle.ts';

const requireAddon = createRequire(process.env.EXILED_HOOK_PACKAGE);
const { uIOhook } = requireAddon('./');
assert.ok(process.env.EXILED_TEST_DISPLAY);
assert.equal(process.env.DISPLAY, process.env.EXILED_TEST_DISPLAY);
app.disableHardwareAcceleration();
const delay = ms => new Promise(resolve => setTimeout(resolve, ms));
const inject = () => {
  const result = spawnSync('python3', [process.env.EXILED_INPUT_SCRIPT], { timeout: 5000 });
  assert.equal(result.status, 0, result.stderr?.toString());
};
let lifecycle;
app.on('before-quit', () => lifecycle?.shutdown());

app.whenReady().then(async () => {
  for (let cycle = 0; cycle < 10; cycle++) {
    let keyboard = 0;
    let mouse = 0;
    uIOhook.removeAllListeners();
    uIOhook.on('keydown', () => keyboard++);
    uIOhook.on('mousemove', () => mouse++);
    lifecycle = new HookLifecycle(uIOhook, event => console.log(event));
    lifecycle.start();
    inject();
    await delay(100);
    assert.ok(keyboard > 0, 'control must deliver keyboard events');
    assert.ok(mouse > 0, 'control must deliver mouse events');
    const before = { keyboard, mouse };
    inject(); // Queued events cannot run on JS until this synchronous call returns.
    lifecycle.shutdown();
    lifecycle.shutdown();
    assert.equal(lifecycle.start(), false);
    await delay(100);
    assert.deepEqual({ keyboard, mouse }, before, 'queued events delivered after stop');
    console.log(JSON.stringify({ cycle, keyboard, mouse, result: 'passed' }));
  }
  // Exercise the actual Electron before-quit event with pending native input.
  lifecycle = new HookLifecycle(uIOhook, event => console.log(event));
  lifecycle.start();
  inject();
  app.quit();
}).catch(error => {
  console.error(error);
  try { lifecycle?.shutdown(); } finally { app.exit(1); }
});
