import assert from 'node:assert/strict'
import { test, after } from 'node:test'
import { mkdtempSync, readFileSync, readdirSync, writeFileSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { pathToFileURL } from 'node:url'

const dir = mkdtempSync(join(tmpdir(), 'txstreet-'))
after(() => rmSync(dir, { recursive: true, force: true }))
for (const name of readdirSync('denny-txstreet').filter((name) => name.endsWith('.template'))) {
  const data = readFileSync(join('denny-txstreet', name), 'utf8')
  assert.doesNotMatch(data, /\$[{a-zA-Z_]/, 'Umbrel would substitute shell variables in ' + name)
  writeFileSync(join(dir, name.slice(0, -9)), data)
}
const { boarding, Street, entry, makeRPC } = await import(pathToFileURL(join(dir, 'core.mjs')))
const id = (n) => n.toString(16).padStart(64, '0')
const tx = { time: 10, fees: { base: 0.00001833 }, vsize: 141 }
test('fee and block estimates, exact capacity and sampled mode', () => {
  const pool = new Map([
    [id(1), { id: id(1), size: 400000, rate: 1, time: 8 }],
    [id(2), { id: id(2), size: 600000, rate: 2, time: 9 }],
    [id(3), { id: id(3), size: 400000, rate: 3, time: 7 }],
  ])
  assert.equal(entry(id(0), tx).rate, 13)
  assert.equal(entry(id(0), tx).fee, 1833)
  assert.equal(boarding(pool, false).buses[0].bytes, 1000000)
  assert.equal(pool.get(id(1)).bus, 2)
  assert.equal(boarding(pool, true, 1400000).buses.length, 0)
  assert.equal(pool.get(id(3)).bus, null)
})
test('connection state, replacement, evictions, reorg and reconnection', async () => {
  let first = true,
    tip = id(1),
    pending = { [id(5)]: tx }
  const street = new Street(async (method, args, batch) => {
    switch (method) {
      case 'getblockchaininfo':
        return { bestblockhash: tip, initialblockdownload: first, chain: 'regtest', blocks: 1 }
      case 'getmempoolinfo':
        return { size: Object.keys(pending).length, bytes: 141, total_fee: 0, mempoolminfee: 0.00001 }
      case 'getblock':
        return { tx: [tip], height: 1, time: 1 }
      case 'getrawmempool':
        return pending
      case 'getmempoolentry':
        assert.ok(batch)
        return args.map(([id]) => pending[id] || null)
      default:
        throw Error(method)
    }
  })
  street.zmq = true
  await street.update(1000)
  assert.equal(street.state.status, 'syncing')
  first = false
  await street.update(2000)
  assert.equal((await street.lookup(id(5))).fee, 1833)
  pending = { [id(6)]: tx }
  street.event('R', id(5))
  street.event('A', id(6))
  await street.update(3000)
  assert.equal(await street.lookup(id(5)), null)
  assert.equal((await street.lookup(id(6))).bus, 1)
  pending = {}
  street.event('gap')
  await street.update(4000)
  assert.equal(street.state.people.length, 0)
  tip = id(2)
  await street.update(5000)
  assert.equal(await street.lookup(id(1)), null)
  assert.equal((await street.lookup(id(2))).confirmed, 1)
})
test('large pools use a bounded, labelled sample and exact node totals', async () => {
  const all = Array.from({ length: 20000 }, (_, i) => id(i))
  const s = new Street(async (method, args, batch) => {
    if (method === 'getblockchaininfo') return { bestblockhash: id(50000), blocks: 1 }
    if (method === 'getblock') return { tx: [], height: 1 }
    if (method === 'getmempoolinfo')
      return { size: all.length, bytes: 3000000, total_fee: 0.2, mempoolminfee: 0.00001 }
    if (method === 'getrawmempool') {
      assert.deepEqual(args, [false])
      return all
    }
    if (method === 'getmempoolentry') return batch ? args.map(() => tx) : tx
  })
  await s.update(10000)
  assert.equal(s.state.size, 20000)
  assert.equal(s.state.sampled, true)
  assert.ok(s.pool.size <= 600 && s.state.people.length <= 120)
  assert.equal((await s.lookup(id(19999))).rate, 13)
  assert.equal(await s.lookup('not a txid'), null)
})
test('RPC surface is read-only', async () => {
  const rpc = makeRPC({})
  await assert.rejects(rpc('sendrawtransaction'), /Unsupported/)
  await assert.rejects(rpc('getwalletinfo'), /Unsupported/)
})
