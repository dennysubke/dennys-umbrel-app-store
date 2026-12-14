// Authorize only the inline hydration scripts emitted by this exact export.
import { readFileSync, writeFileSync } from 'node:fs'
import { createHash } from 'node:crypto'

const hashes = new Set()
for (const page of ['index', 'resume-builder', 'resume-import', 'resume-parser']) {
  const html = readFileSync('out/' + page + '.html', 'utf8')
  if (!html.includes('/source.tar.gz') || /ghbtns\.com|_vercel\/insights/.test(html)) throw new Error(page)
  for (const match of html.matchAll(/<script>([\s\S]*?)<\/script>/g)) {
    const hash = createHash('sha256').update(match[1]).digest('base64')
    hashes.add("'sha256-" + hash + "'")
  }
}
if (!hashes.size) throw new Error('Missing Next.js bootstrap scripts')
const config = readFileSync('packaging/nginx.conf', 'utf8')
writeFileSync('nginx.conf', config.replace('SCRIPT_HASHES', [...hashes].join(' ')))
