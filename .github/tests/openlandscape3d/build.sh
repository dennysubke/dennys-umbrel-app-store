#!/usr/bin/env bash
# Build the static planner with Node 24, GNU tar and the upstream lockfile.
set -euo pipefail
export LC_ALL=C TZ=UTC
here=$(cd "$(dirname "$0")" && pwd)
runtime="$here/../../../denny-openlandscape3d"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work"
source_rev=f70ff716d1bf30208046d43d319d2972b2254334
download() {
  curl -fsSL --retry 3 "$1" -o "$2"
  echo "$3  $2" | sha256sum --check
}
download "https://codeload.github.com/laanlabs/openlandscape3d-cloud/tar.gz/$source_rev" upstream.tgz 9a16326231c06e50dba05477ea5da43c256b1c242351c1a8f82cbe99302b1e1d
tar xzf upstream.tgz --strip-components=1
git apply "$here/umbrel.patch"
for font in inter fraunces; do
  case "$font" in
    inter) sha=3f4591ec7f7cf1763ce7afb6dc8c4c351ae7c942f18ec344491acb231b27a409 ;;
    fraunces) sha=45e482371436403de974752ad6e837acfcca9165c8ca4bf66d5026f4ca0c8c47 ;;
  esac
  download "https://registry.npmjs.org/@fontsource-variable/$font/-/$font-5.3.2.tgz" "$font.tgz" "$sha"
  tar xOzf "$font.tgz" "package/files/$font-latin-wght-normal.woff2" > "public/$font.woff2"
  tar xOzf "$font.tgz" package/LICENSE > "public/$font-LICENSE.txt"
done
rm public/og.png
npm ci --include=dev --ignore-scripts --no-audit --no-fund
npm run check
npm test
npm run build
cp LICENSE dist/LICENSE.txt
for license in svelte/LICENSE.md three/LICENSE idb-keyval/LICENCE esm-env/LICENSE clsx/license; do
  cp "node_modules/$license" "dist/${license%/*}-LICENSE.txt"
done
cp /usr/share/common-licenses/Apache-2.0 dist/Apache-2.0.txt
if grep -RIlE 'googletagmanager|fonts\.googleapis|fonts\.gstatic|app\.openplan3d\.com/api/handoffs|G-B25TCSWH9J' dist; then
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
