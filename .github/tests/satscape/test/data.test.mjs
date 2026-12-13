import assert from 'node:assert/strict'
import { test } from 'node:test'
import { simulation, publicSource, hex, seeded } from '../client/feed.js'
import { worlds, worldById } from '../client/worlds.js'
import { readFileSync } from 'node:fs'

test('all ten world ids are distinct and have artwork, descriptions and block events', () => {
  assert.equal(worlds.length, 10)
  assert.equal(new Set(worlds.map((w) => w.id)).size, 10)
  for (const world of worlds) {
    assert.equal(worldById(world.id), world)
    for (const text of [world.title, world.note, world.event]) assert.ok(text.length === 2 && text.every(Boolean))
    const art = readFileSync(new URL('../client/art/' + world.id + '.webp', import.meta.url))
    assert.equal(art.toString('ascii', 8, 12), 'WEBP')
  }
})
test('repeatable simulated fees and IDs, correct confirmations and retention', () => {
  const sim = simulation(1024)
  const before = sim.snapshot()
  assert.equal(before.blocks.length, 6)
  assert.ok(before.transactions.length < before.size)
  assert.ok(
    before.transactions.every((tx) => hex.test(tx.id) && tx.rate === Math.round((tx.fee / tx.size) * 100) / 100),
  )
  const [expensive, cheap] = ['max', 'min'].map((fn) =>
    before.transactions.find((t) => t.rate === Math[fn](...before.transactions.map((tx) => tx.rate))),
  )
  sim.mine()
  const after = sim.snapshot()
  assert.equal(after.height, before.height + 1)
  assert.equal(after.size, before.size - (after.blocks[0].count - 1))
  assert.equal(sim.lookup(expensive.id).confirmed, after.height)
  assert.equal(sim.lookup(cheap.id).confirmed, undefined)
  assert.equal(sim.lookup('0000'), null)
  assert.equal(simulation(1024).snapshot().transactions[0].id, before.transactions[0].id)
  for (let i = 0; i < 6; i++) sim.mine()
  assert.equal(sim.lookup(expensive.id), null)
  assert.ok(sim.tick().size > 0)
})
test('public source never forwards search strings and verifies block inclusion', async (t) => {
  const id = 'a'.repeat(64),
    b = 'b'.repeat(64),
    c = 'c'.repeat(64)
  let height = 100
  const calls = []
  t.mock.method(globalThis, 'fetch', async (url, params) => {
    assert.equal(params.credentials, 'omit')
    assert.ok(url.startsWith('https://blockstream.info/api/'))
    calls.push(url)
    const blocks = [{ height: 100, id: b, tx_count: 40, timestamp: 1000, weight: 40000 }]
    if (height === 101) blocks.unshift({ height: 101, id: c, tx_count: 30, timestamp: 1320, weight: 35000 })
    const data = {
      blocks,
      mempool: { count: 98761, vsize: 5000000 },
      'mempool/recent': [
        { txid: id, vsize: 150, fee: 300 },
        { txid: 'invalid', fee: 300, vsize: 150 },
      ],
      ['block/' + c + '/txids']: [id],
    }
    return Response.json(data[url.split('/api/')[1]])
  })
  const feed = publicSource(new AbortController().signal)
  const first = await feed.tick()
  assert.equal(first.size, 98761)
  assert.equal(first.transactions.length, 1)
  assert.equal(first.transactions[0].rate, 2)
  assert.equal(feed.lookup(id).confirmed, undefined)
  assert.equal(feed.lookup('<unknown>'), null)
  assert.equal(calls.length, 3)
  height++
  const second = await feed.tick()
  assert.equal(second.transactions.length, 0)
  assert.equal(feed.lookup(id).confirmed, 101)
  assert.ok(calls.every((path) => !path.includes(id)))
})
test('random sequences are reproducible and bounded', () => {
  const a = seeded(88),
    b = seeded(88)
  for (let i = 0; i < 1000; i++) {
    const n = a()
    assert.equal(n, b())
    assert.ok(n >= 0 && n < 1)
  }
})
