#!/bin/sh
set -eu
umask 077
cd "$(dirname "$0")"
cache=${1:-/cache}
commit=e958e53e4cc43b04459395ece2bf2725df8b33a8
archive_sha=cbf1d63bdc5aaafb918fef489b085c29003c154972f08828f065f0ad14a25617
key=$( { sha256sum install.sh package*.json serve.mjs; node -p "process.version + process.arch"; } | sha256sum | cut -d' ' -f1)
if [ -f "$cache/current/key" ] && [ "$(cat "$cache/current/key")" = "$key" ] &&
   [ -s "$cache/current/site/.next/BUILD_ID" ] && [ -s "$cache/current/site/server.js" ] &&
   [ -d "$cache/current/node_modules/dynalite" ]; then
  echo 'Using the installed copy of openleaf.'
  exit 0
fi

# This job has no access to the document store. Stage everything on disk,
# leaving the last good installation intact if downloads or compilation fail.
work="$cache/work"
rm -rf "$work"
mkdir -p "$work/runtime/scripts" "$work/upstream" "$work/home"
trap 'rm -rf "$work"' EXIT
export HOME="$work/home" npm_config_cache="$work/npm"
export NEXT_TELEMETRY_DISABLED=1 CI=true RAYON_NUM_THREADS=2 CIRCLE_NODE_TOTAL=3
cp serve.mjs package*.json "$work/runtime/"
cd "$work"
node --input-type=module - "$commit" <<'JS'
import { writeFile } from 'node:fs/promises'
import { setTimeout as pause } from 'node:timers/promises'
const url = 'https://codeload.github.com/AashishRichhariya/openleaf/tar.gz/' + process.argv[2]
for (let retry = 0; ; ++retry) {
  try {
    const response = await fetch(url, { signal: AbortSignal.timeout(120000) })
    if (!response.ok) throw new Error('GitHub returned ' + response.status)
    await writeFile('source.tgz', response.body)
    break
  } catch (error) {
    if (retry >= 2) throw error
    await pause(5000)
  }
}
JS
echo "$archive_sha  source.tgz" | sha256sum -c -
tar -xzf source.tgz --strip-components=1 --no-same-owner -C upstream
cp upstream/scripts/local-db.mjs runtime/scripts/
cp upstream/LICENSE upstream/TRADEMARKS.md upstream/THIRD_PARTY_NOTICES.md runtime/
cd runtime
npm ci --include=dev --ignore-scripts --no-audit --no-fund
cd ../upstream
pnpm="$work/runtime/node_modules/.bin/pnpm"
test "$("$pnpm" --version)" = 12.21.0
"$pnpm" install --store-dir "$work/store" --frozen-lockfile --ignore-scripts --reporter=append-only
NEXT_PRIVATE_STANDALONE=1 node node_modules/next/dist/bin/next build
mv .next/standalone ../runtime/site
mv .next/static ../runtime/site/.next/
mv public ../runtime/site/
cd ../runtime
npm prune --omit=dev --ignore-scripts --offline --no-fund --no-audit
test -s site/.next/BUILD_ID
test -s site/server.js
node -e "require('classic-level'); require('dynalite'); require('@aws-sdk/client-dynamodb')"
echo "$key" > key
cd "$cache"
rm -rf previous
if [ -d current ]; then mv current previous; fi
mv work/runtime current
rm -rf previous
echo 'openleaf is ready.'
