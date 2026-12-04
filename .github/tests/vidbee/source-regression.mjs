/**
 * Run the actual pinned upstream proxy and SQLite migration/merge functions.
 * The HTTP upstream and SSR renderer are fixtures; logging alone is stubbed.
 * This is a source-level regression test, not a Docker or umbrelOS boot test.
 * Usage: node source-regression.mjs /path/to/VidBee-git-checkout
 */
import assert from 'node:assert/strict'
import { execFileSync } from 'node:child_process'
import { createHash } from 'node:crypto'
import { once } from 'node:events'
import fs from 'node:fs'
import { createServer } from 'node:http'
import { createRequire } from 'node:module'
import os from 'node:os'
import path from 'node:path'
import test, { after } from 'node:test'
import { pathToFileURL } from 'node:url'
import { build } from 'esbuild'
import Database from 'better-sqlite3'

const upstream = process.argv[2]
if (!upstream) throw new Error('Provide a VidBee git checkout containing both pinned revisions')
const revision = '14dcdaea9b75239f0f7cf0bd2cc22c1a06493bb2'
const baseline = '8c7bb64d338d8f80b7c5fdb98132c6351e6d7abc'
const source = (ref, name) => execFileSync('git', ['-C', upstream, 'show', `${ref}:${name}`], { encoding: 'utf8' })
const temporary = fs.mkdtempSync(path.join(os.tmpdir(), 'vidbee-source-review-'))
after(() => fs.rmSync(temporary, { recursive: true, force: true }))
const write = (name, data) => {
  const file = path.join(temporary, name)
  fs.mkdirSync(path.dirname(file), { recursive: true })
  fs.writeFileSync(file, data)
  return file
}
const ddlFrom = (ref) => {
  const content = source(ref, 'packages/db/src/task-queue.ts')
  const match = content.match(/export const TASK_QUEUE_DDL_V1 = `([\s\S]*?)`/)
  assert.ok(match, 'Upstream must still provide its authoritative SQL DDL')
  return match[1]
}
const ddl = ddlFrom(revision)
const oldDdl = ddlFrom(baseline)
const sqlModule = write('ddl.mjs', `export const TASK_QUEUE_DDL_V1 = ${JSON.stringify(ddl)}`)
const priority = source(revision, 'packages/task-queue/src/types.ts').match(/PRIORITY_BACKGROUND[^=]*=\s*(\d+)/)
assert.ok(priority)
const priorityModule = write('priority.mjs', `export const PRIORITY_BACKGROUND = ${priority[1]}`)
const logger = write('logger.mjs', 'export const log={info(){},error(){},warn(){},debug(){}}; export const initVidbeeLogger=()=>{};')
const require = createRequire(import.meta.url)
fs.mkdirSync(path.join(temporary, 'node_modules'))
fs.symlinkSync(path.dirname(require.resolve('better-sqlite3/package.json')), path.join(temporary, 'node_modules/better-sqlite3'), 'dir')
const bundle = async (input, outfile) => {
  await build({
    entryPoints: [input], outfile, bundle: true, platform: 'node', format: 'esm', target: 'node22',
    external: ['better-sqlite3'],
    alias: { '@vidbee/db/task-queue': sqlModule, '@vidbee/task-queue': priorityModule, '@vidbee/logger/script': logger, '@vidbee/logger': logger },
  })
}
await bundle(write('server-source.mjs', source(revision, 'apps/web/server.mjs')), path.join(temporary, 'server.mjs'))
await bundle(write('migration-source.ts', source(revision, 'apps/api/scripts/migrate-history.ts')), path.join(temporary, 'migration.mjs'))
await bundle(write('merge-source.ts', source(revision, 'packages/transcription/src/migrate-task-queue-db.ts')), path.join(temporary, 'merge.mjs'))
const { createWebServer } = await import(pathToFileURL(path.join(temporary, 'server.mjs')))
const { mergeLegacyTaskQueueDb } = await import(pathToFileURL(path.join(temporary, 'merge.mjs')))
const listen = async (server) => {
  server.listen(0, '127.0.0.1')
  await once(server, 'listening')
  return `http://127.0.0.1:${server.address().port}`
}
const close = async (server) => {
  server.closeAllConnections()
  await new Promise((resolve) => server.close(resolve))
}

test('production proxy preserves RPC body, query and same-origin auth cookie', async () => {
  const api = createServer(async (req, res) => {
    let body = ''
    for await (const chunk of req) body += chunk
    res.setHeader('content-type', 'application/json')
    res.end(JSON.stringify({ url: req.url, body, cookie: req.headers.cookie, host: req.headers['x-forwarded-host'] }))
  })
  const apiUrl = await listen(api)
  const web = createWebServer({ apiUrl })
  try {
    const origin = await listen(web)
    const response = await fetch(`${origin}/rpc/history/list?cursor=abc`, {
      method: 'POST', headers: { 'content-type': 'application/json', cookie: 'umbrel_session=fixture' }, body: '{"limit":7}',
    })
    assert.equal(response.status, 200)
    const payload = await response.json()
    assert.deepEqual(payload, { url: '/rpc/history/list?cursor=abc', body: '{"limit":7}', cookie: 'umbrel_session=fixture', host: new URL(origin).host })
  } finally { await close(web); await close(api) }
})

test('production proxy streams events and image bytes through the web origin', async () => {
  const api = createServer((req, res) => {
    if (req.url === '/events') {
      res.setHeader('content-type', 'text/event-stream')
      res.end('data: {"fixture":true}\n\n')
    } else {
      assert.equal(req.url, '/images?url=https%3A%2F%2Fexample.invalid%2Fa.png')
      res.setHeader('content-type', 'image/png')
      res.end(Buffer.from([137, 80, 78, 71]))
    }
  })
  const web = createWebServer({ apiUrl: await listen(api) })
  try {
    const origin = await listen(web)
    const events = await fetch(`${origin}/events`)
    assert.equal(events.headers.get('content-type'), 'text/event-stream')
    assert.equal(await events.text(), 'data: {"fixture":true}\n\n')
    const image = await fetch(`${origin}/images?url=https%3A%2F%2Fexample.invalid%2Fa.png`)
    assert.deepEqual(Buffer.from(await image.arrayBuffer()), Buffer.from([137, 80, 78, 71]))
  } finally { await close(web); await close(api) }
})

test('root and static files work without an external API URL in the browser', async () => {
  const clientDirectory = path.join(temporary, 'client')
  write('client/assets/review.js', 'window.fixture=true;')
  const web = createWebServer({ clientDirectory, serverEntry: { fetch: () => new Response('<html>fixture SSR</html>', { headers: { 'content-type': 'text/html' } }) } })
  try {
    const origin = await listen(web)
    assert.equal(await (await fetch(origin)).text(), '<html>fixture SSR</html>')
    const asset = await fetch(`${origin}/assets/review.js`)
    assert.equal(await asset.text(), 'window.fixture=true;')
    assert.ok(asset.headers.get('cache-control').includes('immutable'))
  } finally { await close(web) }
})

test('API failure is surfaced as 502 rather than a false healthy RPC response', async () => {
  const temporaryServer = createServer()
  const apiUrl = await listen(temporaryServer)
  await close(temporaryServer)
  const web = createWebServer({ apiUrl })
  try {
    const response = await fetch(`${await listen(web)}/rpc/history/list`)
    assert.equal(response.status, 502)
  } finally { await close(web) }
})

test('legacy history and existing queues survive the actual 2.1 migration and a repeated start', () => {
  const root = path.join(temporary, 'migration-fixture')
  const downloads = path.join(root, 'downloads')
  const data = path.join(root, 'app-data')
  fs.mkdirSync(path.join(downloads, '.vidbee'), { recursive: true })
  fs.mkdirSync(data)
  const legacyPath = path.join(data, 'vidbee.db')
  const legacy = new Database(legacyPath)
  legacy.exec(source(baseline, 'apps/desktop/resources/drizzle/0000_swift_aaron_stack.sql'))
  const insertHistory = legacy.prepare('INSERT INTO download_history (id,url,title,type,status,downloaded_at,sort_key,download_path,saved_file_name) VALUES (?,?,?,?,?,?,?,?,?)')
  for (const [id, status] of [['legacy-completed','completed'], ['legacy-error','error'], ['legacy-cancelled','cancelled'], ['legacy-active','downloading']]) {
    insertHistory.run(id, 'https://example.invalid/video', 'Fixture', 'video', status, 1000, 1000, '/data/downloads', 'Grüße.mp4')
  }
  legacy.close()
  const digest = () => createHash('sha256').update(fs.readFileSync(legacyPath)).digest('hex')
  const originalDigest = digest()
  const queuePath = path.join(downloads, '.vidbee/task-queue.db')
  const queue = new Database(queuePath)
  queue.exec(oldDdl)
  const insertQueue = queue.prepare('INSERT INTO tasks (id,kind,status,entered_status_at,priority,group_key,max_attempts,created_at,updated_at,input_json) VALUES (?,?,?,?,?,?,?,?,?,?)')
  for (const [id, status] of [['existing-completed','completed'], ['existing-queued','queued'], ['existing-paused','paused']]) {
    insertQueue.run(id, 'video', status, 1000, 20, 'fixture', 3, 1000, 1000, '{"url":"https://example.invalid/video"}')
  }
  queue.exec("INSERT INTO process_journal (ts,op,task_id,pid) VALUES (1000,'spawn','existing-completed',1234)")
  queue.close()
  const migrate = () => execFileSync(process.execPath, [path.join(temporary, 'migration.mjs')], {
    env: { ...process.env, VIDBEE_DOWNLOAD_DIR: downloads, VIDBEE_HISTORY_STORE_PATH: legacyPath, VIDBEE_PERSIST_QUEUE: '1' },
    stdio: 'pipe',
  })
  migrate()
  assert.equal(digest(), originalDigest, 'The legacy history DB must remain byte-for-byte unchanged')
  const target = new Database(path.join(downloads, '.vidbee/vidbee.db'))
  target.exec(ddl)
  const merge = () => mergeLegacyTaskQueueDb({ target, legacyPath: queuePath, openLegacy: (file) => new Database(file) })
  try {
    assert.equal(merge().tasksCopied, 6)
    assert.equal(target.prepare('SELECT COUNT(*) AS n FROM tasks').get().n, 6)
    assert.equal(target.prepare("SELECT status FROM tasks WHERE id='legacy-error'").get().status, 'failed')
    assert.equal(target.prepare("SELECT status FROM tasks WHERE id='existing-paused'").get().status, 'paused')
    assert.equal(JSON.parse(target.prepare("SELECT output_json FROM tasks WHERE id='legacy-completed'").get().output_json).filePath, '/data/downloads/Grüße.mp4')
    assert.ok(fs.existsSync(`${queuePath}.migrated`))
    migrate()
    assert.equal(merge().tasksCopied, 0)
    assert.equal(target.prepare('SELECT COUNT(*) AS n FROM tasks').get().n, 6)
    assert.equal(target.prepare('SELECT COUNT(*) AS n FROM process_journal').get().n, 1)
    assert.equal(target.pragma('integrity_check', { simple: true }), 'ok')
    assert.equal(digest(), originalDigest)
  } finally { target.close() }
})
