import assert from 'node:assert/strict'
import { test } from 'node:test'
import { project, Observer, entry, makeRPC } from '../server/core.mjs'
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
  assert.equal(project(pool, false).groups[0].bytes, 1000000)
  assert.equal(pool.get(id(1)).group, 2)
  assert.equal(project(pool, true, 1400000).groups.length, 0)
  assert.equal(pool.get(id(3)).group, null)
})
test('connection state, replacement, evictions, reorg and reconnection', async () => {
  let first = true,
    tip = id(1),
    pending = { [id(5)]: tx }
  const observer = new Observer(async (method, args, batch) => {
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
        if (!batch) return pending[args[0]] || null
        return args.map(([id]) => pending[id] || null)
      default:
        throw Error(method)
    }
  })
  observer.zmq = true
  await observer.update(1000)
  assert.equal(observer.state.status, 'syncing')
  first = false
  await observer.update(2000)
  assert.equal((await observer.lookup(id(5))).fee, 1833)
  pending = { [id(6)]: tx }
  observer.event('R', id(5))
  observer.event('A', id(6))
  await observer.update(3000)
  assert.equal(await observer.lookup(id(5)), null)
  assert.equal((await observer.lookup(id(6))).group, 1)
  pending = {}
  observer.event('gap')
  await observer.update(4000)
  assert.equal(observer.state.transactions.length, 0)
  tip = id(2)
  await observer.update(5000)
  assert.equal(await observer.lookup(id(1)), null)
  assert.equal((await observer.lookup(id(2))).confirmed, 1)
})
test('large pools use a bounded, labelled sample and exact node totals', async () => {
  const all = Array.from({ length: 20000 }, (_, i) => id(i))
  const s = new Observer(async (method, args, batch) => {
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
  assert.ok(s.pool.size <= 600 && s.state.transactions.length <= 120)
  assert.equal((await s.lookup(id(19999))).rate, 13)
  assert.equal(await s.lookup('not a txid'), null)
})
test('RPC surface is read-only', async () => {
  const rpc = makeRPC({})
  await assert.rejects(rpc('sendrawtransaction'), /Unsupported/)
  await assert.rejects(rpc('getwalletinfo'), /Unsupported/)
})
