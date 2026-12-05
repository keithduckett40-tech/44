// Local test: runs Code.gs against in-memory fakes of SpreadsheetApp etc.
const fs = require('fs');
const vm = require('vm');
const assert = require('assert');

function fakeSheet(name) {
  const rows = [];
  return {
    name, rows,
    appendRow: (r) => rows.push([...r]),
    getRange: (a, b, c, d) => {
      if (typeof a === 'string') return { getValues: () => rows.slice(1).map((r) => [r[0]]), setFontWeight() { return this; }, setBackground() { return this; }, setFontColor() { return this; } };
      return {
        setValues: (v) => v[0].forEach((x, i) => (rows[a - 1][b - 1 + i] = x)),
        setFontWeight() { return this; }, setBackground() { return this; }, setFontColor() { return this; },
      };
    },
    getDataRange: () => ({ getValues: () => rows.map((r) => [...r]) }),
    setFrozenRows() {},
  };
}
const sheets = {};
const ctx = {
  console, JSON, Date, String, Number, parseInt, module: { exports: {} },
  PropertiesService: { getScriptProperties: () => ({ getProperty: () => 'x' }) },
  SpreadsheetApp: { getActive: () => ({ getSheetByName: (n) => sheets[n], insertSheet: (n) => (sheets[n] = fakeSheet(n)) }) },
  LockService: { getScriptLock: () => ({ waitLock() {}, releaseLock() {} }) },
  Session: { getScriptTimeZone: () => 'UTC' },
  Utilities: { formatDate: (d) => 'Dec 5' },
};
vm.createContext(ctx);
vm.runInContext(fs.readFileSync(__dirname + '/Code.gs', 'utf8'), ctx);
const { handleCommand_ } = ctx.module.exports;
const m = (user, text) => handleCommand_({ text, from: { username: user, id: 1 } });

vm.runInContext("settingsSheet_().appendRow(['@boss'])", ctx);
assert.equal(m('rando', '/add @amy 10 help'), 'Only admins can change points.');
assert.match(m('boss', '/add @amy 10 great answer'), /New balance: 10/);
assert.match(m('boss', '/add @bob 25 event'), /New balance: 25/);
assert.match(m('boss', '/remove @amy 3 spam'), /New balance: 7/);
assert.equal(m('amy', '/points'), '@amy has 7 points.');
assert.equal(m('amy', '/points @bob'), '@bob has 25 points.');
assert.equal(m('amy', '/top'), 'Leaderboard\n1. @bob: 25\n2. @amy: 7');
assert.match(m('amy', '/history'), /-3 \(spam\)/);
console.log('all Telegram points tests passed');
