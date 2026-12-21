// Adapt only the compiled copy of the pinned upstream web client. Fail a
// future upgrade if a patch loses its target instead of silently skipping it.
const { readFileSync, writeFileSync } = require('node:fs')
function replace(path, match, replacement) {
  const source = readFileSync(path, 'utf8')
  const result = source.replace(match, replacement)
  if (source === result) throw new Error('Review Freehire integration in ' + path)
  writeFileSync(path, result)
}

// No hosted usage tracking, sign-in emails or public MCP setup on the LAN.
replace('src/lib/trackers.ts', '  initTrackers(config());', '  return;')
replace('src/app.html', /\s*<link rel="dns-prefetch" href="https:\/\/www\.googletagmanager\.com" \/>/, '')
for (const name of ['EmailVerificationBanner', 'CliBanner', 'CookieConsent']) {
  replace('src/routes/+layout.svelte', '<' + name + ' />', '')
}
replace('src/lib/components/Footer.svelte', /<button type="button" onclick=\{reopen\}[^>]*>\s*Cookie settings\s*<\/button>/, '')

// The hosted hero rounds down to the nearest 100,000 and falls back to
// millions. Show the real local snapshot, including on an initial cold start.
const hero = 'src/lib/components/HomeLandingView.svelte'
replace(hero, /const jobsFigure = \$derived\([\s\S]*?\n  \);/,
  "const jobsFigure = $derived(scale?.unique_open_jobs?.toLocaleString('en-US'));")
replace(hero, /\{jobsFigure\} live postings\.[\s\S]*?Free and open source\./,
  '{#if jobsFigure}{jobsFigure} open positions in your local catalogue.{:else}Your local catalogue is updating. Check back in a few minutes.{/if}')
for (const route of ['src/routes/+page.svelte', 'src/routes/jobs/+page.svelte']) {
  replace(route, /8\.2M\+ /g, '')
}
