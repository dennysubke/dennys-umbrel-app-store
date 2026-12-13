import assert from 'node:assert/strict'
import { test } from 'node:test'
import { Stage } from '../client/stage.js'
import { worlds } from '../client/worlds.js'
import { simulation } from '../client/feed.js'

test('ten renderers handle focus, resizing, blocks, empty pools and reconnects', (t) => {
  let pixels = 0
  const ctx = {
    save() {},
    restore() {},
    translate() {},
    scale() {},
    setTransform() {},
    drawImage() {},
    stroke() {},
    arc() {},
    beginPath() {},
    fillText() {},
    closePath() {},
    ellipse() {},
    moveTo() {},
    lineTo() {},
    fill() {},
    createLinearGradient() {
      return { addColorStop() {} }
    },
    createRadialGradient() {
      return { addColorStop() {} }
    },
    globalAlpha: 1,
    fillRect(x, y, w, h) {
      if (!Number.isFinite(x + y + w + h)) assert.fail('nonfinite sprite coordinates')
      pixels++
    },
  }
  const canvas = {
    clientWidth: 1365,
    clientHeight: 645,
    getContext: () => ctx,
    getBoundingClientRect() {
      return { x: 0, y: 0, width: canvas.clientWidth, height: canvas.clientHeight }
    },
  }
  globalThis.document = { createElement: () => ({ ...canvas }) }
  globalThis.ResizeObserver = class {
    observe() {}
  }
  globalThis.Image = class {
    complete = true
    naturalWidth = 1254
    decode() {
      return Promise.resolve()
    }
  }
  t.after(() => {
    delete globalThis.document
    delete globalThis.ResizeObserver
    delete globalThis.Image
  })
  const scene = new Stage(canvas, worlds[0])
  for (const [w, h] of [
    [1365, 645],
    [390, 565],
    [320, 340],
    [844, 220],
  ]) {
    canvas.clientWidth = w
    canvas.clientHeight = h
    scene.size()
    for (const world of worlds) {
      const pool = simulation(99197)
      const pending = pool.snapshot()
      const chosen = pending.transactions.at(-1)
      scene.setWorld(world)
      scene.update(pending)
      scene.focus = chosen
      scene.frame(0.033)
      const marker = scene.marker
      assert.equal(marker?.tx.id, chosen.id, world.id + ' focus')
      assert.ok(scene.hit((marker.x * w) / scene.w, (marker.y * h) / 320)?.tx)
      scene.focus = null
      pool.mine()
      scene.update(pool.snapshot())
      assert.equal(scene.began, scene.t)
      for (const dt of [0.01, 0.88, 1.8, 1.22, 5]) scene.frame(dt)
      scene.update({ ...pending, size: 0, transactions: [] })
      scene.paint()
      assert.equal(scene.hits.filter((x) => x.tx).length, 0)
      scene.update({ status: 'offline' })
      scene.update(pending)
      scene.frame(0.05)
      assert.ok(scene.hits.some((h) => h.tx))
    }
  }
  assert.ok(pixels > 200000)
})
test('congested circular lanes maintain separation across the finish line', () => {
  const scene = { positions: new Map(), w: 420, t: 0 }
  const cars = [1, 59, 48, 152, 45, 75, 90]
  for (let i = 0; i < 1200; i++) {
    const x = Stage.prototype.lane.call(scene, 'traffic', cars, (n) => n, 30, 51)
    for (let j = 0; j < x.length; j++) assert.ok((x[(j + 1) % x.length] - x[j] + 480) % 480 > 50.99)
    scene.t += 0.05
  }
})
