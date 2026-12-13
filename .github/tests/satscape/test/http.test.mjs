import { test } from 'node:test'
import { once } from 'node:events'
import { spawn } from 'node:child_process'
import { createServer } from 'node:net'
import assert from 'node:assert/strict'
import { fileURLToPath } from 'node:url'

test('standalone server exposes client assets and read-only routes only', { timeout: 15000 }, async (t) => {
  const reserve = createServer()
  reserve.listen(0, '127.0.0.1')
  await once(reserve, 'listening')
  const { port } = reserve.address()
  reserve.close()
  await once(reserve, 'close')
  const child = spawn(process.execPath, [fileURLToPath(new URL('../server/server.mjs', import.meta.url))], {
    env: {
      ...process.env,
      BITCOIN_HOST: '',
      BITCOIN_RPC_PASS: 'not-a-real-secret',
      HOST: '127.0.0.1',
      PORT: String(port),
    },
    stdio: ['ignore', 'pipe', 'inherit'],
  })
  t.after(() => child.kill())
  await once(child.stdout, 'data')
  const api = (path, params) => fetch('http://127.0.0.1:' + port + path, params)
  for (const name of ['/', '/app.js', '/stage.js', '/fonts/inter.woff2', '/art/sea.webp', '/mark.svg']) {
    const r = await api(name)
    assert.equal(r.status, 200)
    assert.ok(r.headers.has('content-security-policy'))
    const tag = r.headers.get('etag')
    assert.ok(tag)
    await r.arrayBuffer()
    assert.equal((await api(name, { headers: { 'If-None-Match': tag } })).status, 304)
  }
  assert.equal((await (await api('/health')).json()).status, 'demo')
  assert.equal((await (await api('/api/state')).json()).status, 'demo')
  assert.equal(await (await api('/runtime.js')).text(), 'window.SATSCAPE_NODE = false;')
  const widget = await (await api('/api/widget')).json()
  assert.equal(widget.type, 'four-stats')
  assert.deepEqual(widget.items.map(({ text }) => text), ['—', '—', '—', '—'])
  for (const url of [
    '/server/core.mjs',
    '/package.json',
    '/api/tx/bad',
    '/.env',
    '/api/rpc',
    '/test/core.test.mjs',
  ]) {
    assert.equal((await api(url)).status, 404)
  }
  assert.equal((await api('/api/state', { method: 'POST' })).status, 405)
})
