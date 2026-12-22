// Keep the database on loopback. The upstream helper creates a missing
// table and supplies local-only SDK settings, including dummy credentials.
import {spawn} from 'node:child_process'
import {once} from 'node:events'
import {setTimeout as delay} from 'node:timers/promises'
import dynalite from 'dynalite'
import {DEV_LOCAL, devLocalEnv, ensureTable, localClient, sdk} from './scripts/local-db.mjs'

process.umask(0o077)
const db = dynalite({path: process.argv[2] || '/documents', createTableMs: 1})
db.listen(8000, '127.0.0.1')
await once(db, 'listening')
const client = localClient(DEV_LOCAL)
const {DescribeTableCommand} = sdk()
await ensureTable(client, DEV_LOCAL.table)
for (let retry = 0; ; ++retry) {
  const {Table} = await client.send(new DescribeTableCommand({TableName: DEV_LOCAL.table}))
  if (Table.TableStatus === 'ACTIVE') break
  if (retry >= 100) throw new Error('Document table did not become active')
  await delay(100)
}
client.destroy()

// Drain the web server before closing LevelDB on an Umbrel stop or upgrade.
const web = spawn(process.execPath, ['site/server.js'], {
  cwd: import.meta.dirname, stdio: 'inherit', env: devLocalEnv(process.env)
})
let stopping = false
for (const signal of ['SIGINT', 'SIGTERM']) {
  process.once(signal, () => {
    stopping = true
    web.kill('SIGTERM')
  })
}
await once(web, 'exit')
await new Promise((resolve, reject) => db.close(error => error ? reject(error) : resolve()))
process.exitCode = stopping ? 0 : 1
