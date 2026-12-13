// spritesheetc alpha5 has no Linux ARM64 binary. Pack the original SVGs from
// Suroi's normal map with Skia on both CPUs. Emit the two PixiJS resolutions.
import { readFileSync, readdirSync, mkdirSync, writeFileSync } from 'node:fs'
import { basename, join } from 'node:path'
import { createHash } from 'node:crypto'
import { createCanvas, loadImage } from '@napi-rs/canvas'
import { MaxRectsPacker } from 'maxrects-packer'

const files = new Map()
function collect(path) {
  if (path.endsWith('.txt')) {
    for (const line of readFileSync(path, 'utf8').split(/\r?\n/)) {
      if (line.trim() && !line.startsWith('#')) collect(line.trim())
    }
  } else if (path.endsWith('.svg')) {
    files.set(basename(path, '.svg'), path)
  } else {
    for (const entry of readdirSync(path, {withFileTypes: true})) {
      if (entry.isDirectory() || entry.name.endsWith('.svg')) collect(join(path, entry.name))
    }
  }
}

collect('public/img/game/manifests/normal.txt')
const variant = process.argv[2]
if (!['low', 'high'].includes(variant)) throw new Error('Expected low or high')
const scale = variant === 'low' ? 0.5 : 1
const max = 4096 * scale
const packer = new MaxRectsPacker(max - 8, max - 8, 4, {pot: false, square: false, allowRotation: false})
const sizes = []
for (const [name, path] of files) {
  const sprite = await loadImage(readFileSync(path))
  if (!sprite.width || !sprite.height) throw new Error('Empty frame in ' + path)
  sizes.push({width: Math.ceil(sprite.width * scale), height: Math.ceil(sprite.height * scale), data: {name, path}})
}
packer.addArray(sizes)
mkdirSync('public/img/atlases', {recursive: true})
const sheets = []
for (const {width, height, rects} of packer.bins) {
  if (Math.max(width, height) > max) throw new Error('Oversized game texture')
  const page = createCanvas(width, height)
  const ctx = page.getContext("2d")
  const frames = {}
  for (const {x, y, width: w, height: h, data: {name, path}} of rects) {
    const sprite = await loadImage(readFileSync(path))
    ctx.drawImage(sprite, x, y, w, h)
    frames[name] = {frame: {x, y, w, h}, sourceSize: {w, h}}
  }
  const bytes = page.toBuffer('image/png')
  const hash = createHash('sha256').update(bytes).digest('hex').slice(0, 16)
  const image = `img/atlases/normal-${hash}@${scale}x.png`
  writeFileSync(join('public', image), bytes)
  sheets.push({meta: {image, scale, size: {w: width, h: height}}, frames})
}
console.log(`Packed ${files.size} sprites into ${sheets.length} ${variant} resolution atlases`)
writeFileSync(`vite/plugins/${variant}.json`, JSON.stringify(sheets))
