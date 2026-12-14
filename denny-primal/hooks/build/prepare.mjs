import { readFileSync, writeFileSync } from 'node:fs'
import { strict as assert } from 'node:assert'

// Keep Primal's font preloader without enabling inline scripts.
const html = readFileSync('index.html', 'utf8')
const script = html.match(/<script>([\s\S]*?)<\/script>/)
assert.ok(script && script[1].includes('Geist-latin.woff2'))
writeFileSync('public/preload-fonts.js', script[1])
writeFileSync('index.html', html.replace(script[0], '<script src="/preload-fonts.js"></script>')
  .replace('XXXXXXXXXXXXX-GIT-COMMIT-ID-XXXXXXXXXXXX', '17de99fb281ca56531604772763732c6ec189022'))

// The note editor is nested one level deeper than its icon paths assume.
const css = 'src/components/NewNote/EditBox/EditBox.module.scss'
const source = readFileSync(css, 'utf8')
assert.equal(source.match(/url\(\.\.\/\.\.\/assets\/icons\/corner_/g)?.length, 4)
writeFileSync(css, source.replaceAll('url(../../assets/icons/corner_', 'url(../../../assets/icons/corner_'))
