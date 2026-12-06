import assert from 'node:assert/strict';
import { initDb, closeDb } from './dist/db/connection.js';
import { runMigrations } from './dist/db/migrations/index.js';
import { createAgentGroup, getAgentGroup } from './dist/db/agent-groups.js';
import { startCliServer, stopCliServer } from './dist/cli/socket-server.js';
import { SocketTransport } from './dist/cli/socket-client.js';
import './dist/cli/commands/index.js';

const db = await initDb();
await runMigrations(db, undefined, { mode: 'auto' });
const id = 'umbrel-smoke';
if (process.argv[2] === 'first') {
  assert.equal(await getAgentGroup(id), undefined);
  await createAgentGroup({
    id, name: 'Umbrel smoke test', folder: 'umbrel-smoke',
    agent_provider: 'claude', created_at: new Date().toISOString(),
  });
}
await startCliServer();
try {
  const result = await new SocketTransport().sendFrame({ id: 'check', command: 'groups-list', args: {} });
  assert.equal(result.ok, true);
  assert.match(JSON.stringify(result.data), /Umbrel smoke test/);
} finally {
  await stopCliServer();
  await closeDb();
}
