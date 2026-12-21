#!/usr/bin/env bash
set -euo pipefail
umask 022
cd /runtime
source /package/version.sh
if [[ -f "$target/.ready" ]]; then exit 0; fi
trap 'echo failed > /runtime/status' ERR
fetch() {
  curl --proto '=https' --proto-redir '=https' --fail --silent --show-error --location \
    --connect-timeout 20 --max-time 240 --retry 4 -o "$1" "$2"
  echo "$3  $1" | sha256sum --check -
}
echo download > status
rm -rf /runtime/staging
mkdir -p staging/{app,tools} "$HOME"
cd staging
fetch source.tgz https://codeload.github.com/Snouzy/workout-cool/tar.gz/960055dc09a25385f44f997374b2cfe43ac5261a \
  9f456f0a2f3992841b3f9d7c83562e51326605f7636af6492aec4790c376297e
tar -xzf source.tgz --strip-components=1 -C app
fetch app/exercises.json https://raw.githubusercontent.com/yuhonas/free-exercise-db/a304abf2afcf2d2e89db658431f2a1ae52b5ebf1/dist/exercises.json \
  92bc8e1dc8f083023edfdf3e10eae7e829e9f64d3d3631d7d268b438b38dc248
fetch marker.tgz https://registry.npmjs.org/@fontsource/permanent-marker/-/permanent-marker-5.3.1.tgz \
  16e7e9d45dfc8326b65bc057a709510735e5da7f48170ef415951eb1bce95d62
tar -xOf marker.tgz package/files/permanent-marker-latin-400-normal.woff2 > 'app/app/[locale]/marker.woff2'
tar -xOf marker.tgz package/LICENSE > app/public/permanent-marker-LICENSE.txt
fetch pnpm.tgz https://registry.npmjs.org/pnpm/-/pnpm-9.15.9.tgz \
  cf86a7ad764406395d4286a6d09d730711720acc6d93e9dce9ac7ac4dc4a28a7
tar -xzf pnpm.tgz --strip-components=1 -C tools
cd app
echo packages > /runtime/status
cp /package/catalog.cjs /package/pnpm-lock.yaml .
node /package/integrate.mjs
node ../tools/bin/pnpm.cjs install --ignore-scripts --frozen-lockfile --store-dir ../store
node_modules/.bin/prisma generate
echo build > /runtime/status
# No installation-specific keys or live database during compilation.
DATABASE_URL=postgresql://localhost:5432/build BETTER_AUTH_SECRET="$(openssl rand -hex 32)" \
  BETTER_AUTH_URL=http://localhost:3000 NEXT_PUBLIC_APP_URL=http://localhost:3000 \
  NEXT_PUBLIC_SHOW_ADS=false NEXT_PUBLIC_SEASONAL_THEME=false \
  NODE_OPTIONS=--max-old-space-size=3072 node_modules/.bin/next build --webpack
test -s .next/BUILD_ID
rm -rf .next/cache
touch .ready
cd /runtime
mv staging/app "$target"
rm -rf /runtime/staging /runtime/home
echo ready > status
