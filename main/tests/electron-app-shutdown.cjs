// Exercise the packaged main entry and real Electron Tray menu callback on Xvfb.
const { app, Tray } = require('electron');
const { spawnSync } = require('node:child_process');
const assert = require('node:assert/strict');
assert.ok(process.env.EXILED_TEST_DISPLAY);
assert.equal(process.env.DISPLAY, process.env.EXILED_TEST_DISPLAY);
let menu;
const setContextMenu = Tray.prototype.setContextMenu;
Tray.prototype.setContextMenu = function (value) {
  menu = value;
  return setContextMenu.call(this, value);
};
const events = [];
const originalError = console.error;
console.error = (...args) => {
  originalError(...args);
  try {
    const record = JSON.parse(args[0]);
    if (record.event) events.push(record.event);
    if (record.diagnostic === 'exiled-hook-started-v1') {
      setTimeout(() => {
        const result = spawnSync('python3', [process.env.EXILED_INPUT_SCRIPT], { timeout: 5000 });
        assert.equal(result.status, 0);
        const quit = menu.items.find(item => item.label === 'Quit');
        assert.ok(quit, 'real tray Quit item exists');
        quit.click();
      }, 200);
    }
  } catch (error) {
    if (!(error instanceof SyntaxError)) throw error;
  }
};
if (process.env.EXILED_EARLY_QUIT === '1') {
  app.on('ready', () => setTimeout(() => app.quit(), 20));
}
app.on('quit', () => {
  if (process.env.EXILED_EARLY_QUIT === '1') {
    assert.equal(events.includes('hook-started'), false);
  } else {
    assert.deepEqual(events.filter(event => event.startsWith('hook-')),
      ['hook-started', 'hook-stop-started', 'hook-stopped']);
    assert.ok(events.indexOf('hook-stopped') < events.indexOf('will-quit'));
  }
  console.log(JSON.stringify({ result: 'passed', events }));
});
require(process.env.EXILED_APP_ASAR);
