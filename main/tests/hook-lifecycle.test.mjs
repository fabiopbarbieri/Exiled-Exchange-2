import { test } from 'node:test';
import assert from 'node:assert/strict';
import { HookLifecycle } from '../src/HookLifecycle.ts';

test('shutdown stops a started hook once and prevents restart', () => {
  const calls = [];
  const lifecycle = new HookLifecycle({
    start() { calls.push('start'); },
    stop() { calls.push('stop'); },
  }, event => calls.push(event));
  assert.equal(lifecycle.start(), true);
  lifecycle.shutdown();
  lifecycle.shutdown();
  assert.equal(lifecycle.start(), false);
  assert.equal(lifecycle.isClosing, true);
  assert.deepEqual(calls, ['start', 'hook-started', 'hook-stop-started', 'stop', 'hook-stopped']);
});

test('shutdown before delayed initialization never starts or stops the hook', async () => {
  const lifecycle = new HookLifecycle({
    start() { assert.fail('started after shutdown'); },
    stop() { assert.fail('stopped an unstarted hook'); },
  }, () => {});
  const delayedStart = Promise.resolve().then(() => lifecycle.start());
  lifecycle.shutdown();
  assert.equal(await delayedStart, false);
});

test('stop failure is logged and propagated without retry or restart', () => {
  const failure = new Error('native stop failed');
  const events = [];
  let attempts = 0;
  const lifecycle = new HookLifecycle({
    start() {},
    stop() { attempts++; throw failure; },
  }, event => events.push(event));
  lifecycle.start();
  assert.throws(() => lifecycle.shutdown(), error => error === failure);
  lifecycle.shutdown();
  assert.equal(lifecycle.start(), false);
  assert.equal(attempts, 1);
  assert.deepEqual(events, ['hook-started', 'hook-stop-started', 'hook-stop-failed']);
});
