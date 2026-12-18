#!/usr/bin/env bash
# Build the static planner with Node 24, GNU tar and the upstream lockfile.
set -euo pipefail
export LC_ALL=C TZ=UTC
here=$(cd "$(dirname "$0")" && pwd)
runtime="$here/../../../denny-openkitchen3d"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work"
source_rev=bb52bece427237b04c334383ec823ff03ca25512
download() {
  curl -fsSL --retry 3 "$1" -o "$2"
  echo "$3  $2" | sha256sum --check
}
download "https://codeload.github.com/laanlabs/openkitchen3d-cloud/tar.gz/$source_rev" upstream.tgz 63807c8bf387a50683df0d403e6e3ed75e2c26a724ca92e582e2d87c9e522b1f
tar xzf upstream.tgz --strip-components=1
git apply "$here/umbrel.patch"
download 'https://registry.npmjs.org/@fontsource-variable/inter/-/inter-5.3.2.tgz' inter.tgz 3f4591ec7f7cf1763ce7afb6dc8c4c351ae7c942f18ec344491acb231b27a409
tar xOzf inter.tgz package/files/inter-latin-wght-normal.woff2 > public/inter.woff2
tar xOzf inter.tgz package/LICENSE > public/inter-LICENSE.txt
# The upstream Firebase module is only used for hosted-site analytics.
# Keep the typed call sites while excluding the SDK and its configuration.
npm pkg delete dependencies.firebase
cat > src/lib/firebase.ts <<'TS'
export function trackPage(_route: string) {}
export function track(_event: string, _params?: Record<string, unknown>) {}
TS
npm ci --include=dev --ignore-scripts --no-audit --no-fund
npm run check
npm test
npm run build
cp LICENSE dist/LICENSE.txt
for license in svelte/LICENSE.md three/LICENSE idb-keyval/LICENCE lz-string/LICENSE esm-env/LICENSE clsx/license; do
  cp "node_modules/$license" "dist/${license%/*}-LICENSE.txt"
done
cp /usr/share/common-licenses/Apache-2.0 dist/Apache-2.0.txt
if grep -RIlE 'googletagmanager|fonts\.googleapis|fonts\.gstatic|firebaseapp|google-analytics|openkitchen3d-cloud\.web\.app|G-T95YCKH0TG' dist; then
  echo "Unexpected external service in the built site" >&2
  exit 1
fi
tar --sort=name --format=gnu --owner=0 --group=0 --numeric-owner --mtime=@0 --mode='u=rwX,go=rX' -cf - -C dist . | gzip -n -9 > planner.tgz
if [[ ${1:-} == --check ]]; then
  mkdir shipped
  base64 -d "$runtime/planner.b64.template" > shipped/planner.tgz
  (cd shipped && sha256sum --check "$runtime/planner.sha256.template" && tar xzf planner.tgz && rm planner.tgz)
  diff -qr dist shipped
else
  base64 planner.tgz > "$runtime/planner.b64.template"
  sha256sum planner.tgz > "$runtime/planner.sha256.template"
fi
