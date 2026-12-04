import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';
import test from 'node:test';

const source = readFileSync(new URL('../../../denny-overleaf/hooks/init-replica.js', import.meta.url), 'utf8');
const ready = {ok: 1, setName: 'overleaf', ismaster: true};

// Execute the actual Mongo shell script. These fakes verify its decisions and
// exit statuses; they do not replace the required integration test with MongoDB.
function run({status = {ok: 1}, primary = [ready], initialize = {ok: 1}, statusThrows = false} = {}) {
  const calls = {commands: [], initialize: [], sleep: [], primary: 0, output: []};
  const exited = Symbol('quit');
  const sandbox = {
    db: {
      adminCommand(command) {
        calls.commands.push(JSON.parse(JSON.stringify(command)));
        if (statusThrows) throw status;
        return status;
      },
      isMaster() {
        return primary[Math.min(calls.primary++, primary.length - 1)];
      }
    },
    rs: {
      initiate(config) {
        calls.initialize.push(JSON.parse(JSON.stringify(config)));
        return initialize;
      }
    },
    sleep: milliseconds => calls.sleep.push(milliseconds),
    print: value => calls.output.push(value),
    printjson: value => calls.output.push(JSON.stringify(value)),
    quit(code) { calls.exit = code; throw exited; }
  };
  try { vm.runInNewContext(source, sandbox, {timeout: 1000}); }
  catch (error) { if (error !== exited) throw error; }
  return calls;
}

test('existing healthy replica set is reused without initialization', () => {
  const result = run();
  assert.equal(result.exit, 0);
  assert.deepEqual(result.initialize, []);
  assert.deepEqual(result.commands, [{replSetGetStatus: 1}]);
});

test('new database is initialized once and waits for PRIMARY election', () => {
  const result = run({status: {ok: 0, code: 94}, primary: [{ok: 1, ismaster: false}, ready]});
  assert.equal(result.exit, 0);
  assert.deepEqual(result.initialize, [{_id: 'overleaf', members: [{_id: 0, host: 'mongo:27017'}]}]);
  assert.deepEqual(result.sleep, [2000]);
});

test('Mongo shell throwing NotYetInitialized is handled', () => {
  const result = run({status: {code: 94}, statusThrows: true});
  assert.equal(result.exit, 0);
  assert.equal(result.initialize.length, 1);
});

test('already initialized race is accepted only after PRIMARY readiness', () => {
  const result = run({status: {ok: 0, code: 94}, initialize: {ok: 0, code: 23}, primary: [{ok: 1, ismaster: false}, ready]});
  assert.equal(result.exit, 0);
  assert.equal(result.primary, 2);
});

test('authentication failure does not initialize or reconfigure data', () => {
  const result = run({status: {ok: 0, code: 13}});
  assert.equal(result.exit, 1);
  assert.deepEqual(result.initialize, []);
  assert.equal(result.primary, 0);
});

test('unknown thrown status failure is not treated as an empty database', () => {
  const result = run({status: {code: 18}, statusThrows: true});
  assert.equal(result.exit, 1);
  assert.deepEqual(result.initialize, []);
});

test('failed initialization prevents application startup', () => {
  const result = run({status: {ok: 0, code: 94}, initialize: {ok: 0, code: 93}});
  assert.equal(result.exit, 1);
  assert.equal(result.primary, 0);
});

test('existing replica set with an unexpected name is not overwritten', () => {
  const result = run({primary: [{ok: 1, ismaster: true, setName: 'other-set'}]});
  assert.equal(result.exit, 1);
  assert.deepEqual(result.initialize, []);
});

test('standalone MongoDB must not pass as a transaction-ready replica set', () => {
  const result = run({primary: [{ok: 1, ismaster: true}]});
  assert.equal(result.exit, 1);
  assert.equal(result.primary, 60);
});

test('a set that never elects PRIMARY times out without changing data', () => {
  const result = run({primary: [{ok: 1, ismaster: false, setName: 'overleaf'}]});
  assert.equal(result.exit, 1);
  assert.equal(result.primary, 60);
  assert.equal(result.sleep.reduce((a, b) => a + b, 0), 120000);
  assert.deepEqual(result.initialize, []);
});
