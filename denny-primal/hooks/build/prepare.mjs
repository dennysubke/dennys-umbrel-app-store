import { readFileSync, writeFileSync } from 'node:fs'
import { strict as assert } from 'node:assert'

// Keep Primal's font preloader without enabling inline scripts.
const html = readFileSync('index.html', 'utf8')
const start = html.indexOf('<script>')
const end = html.indexOf('</script>', start)
assert.ok(start >= 0 && end > start && start === html.lastIndexOf('<script>'))
const preloader = html.slice(start + '<script>'.length, end)
assert.ok(preloader.includes('Geist-latin.woff2'))
writeFileSync('public/preload-fonts.js', preloader)
const updated = html.slice(0, start) + '<script src="/preload-fonts.js"></script>' + html.slice(end + '</script>'.length)
writeFileSync('index.html', updated
  .replace('XXXXXXXXXXXXX-GIT-COMMIT-ID-XXXXXXXXXXXX', '17de99fb281ca56531604772763732c6ec189022'))

// The note editor is nested one level deeper than its icon paths assume.
const css = 'src/components/NewNote/EditBox/EditBox.module.scss'
const source = readFileSync(css, 'utf8')
assert.equal(source.match(/url\(\.\.\/\.\.\/assets\/icons\/corner_/g)?.length, 4)
writeFileSync(css, source.replaceAll('url(../../assets/icons/corner_', 'url(../../../assets/icons/corner_'))

// A delayed extension probe calls loginGuest() again up to four times.
// Stop probing once the visitor has explicitly selected a sign-in method.
const account = 'src/stores/accountStore.ts'
const store = readFileSync(account, 'utf8')
const retry = 'findActiveLogin(extensionAttempt + 1);'
assert.equal(store.split(retry).length, 2)
writeFileSync(account, store.replace(retry, "if (accountStore.loginType === 'guest') " + retry))
