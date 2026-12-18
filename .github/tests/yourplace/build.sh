#!/usr/bin/env bash
# Build the Your Place site from the 1.9.1 source commit and its npm lockfile.
set -euo pipefail
export LC_ALL=C TZ=UTC
here=$(cd "$(dirname "$0")" && pwd)
runtime="$here/../../../denny-yourplace"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work"
rev=bfa971b0683c1f80867852b41d778fd34dda1143
curl -fsSL --retry 3 "https://codeload.github.com/yourplace3d/3d-city/tar.gz/$rev" -o upstream.tgz
echo '569c391fe75767cc9e52afd0ca3b4efd7b5267464813fb2a7a56c336b321fdcb  upstream.tgz' | sha256sum --check
tar xzf upstream.tgz --strip-components=1
git apply "$here/umbrel.patch"
# Do not cache authenticated pages in the upstream offline service worker.
rm public/sw.js public/screenshot-phone.jpg public/og.jpg
npm ci --include=dev --ignore-scripts --no-audit --no-fund
npm test
npm run build
rm dist/sitemap.xml dist/robots.txt
cmp LICENSE "$runtime/LICENSE"
cp LICENSE dist/LICENSE.txt
cp src/export/glyphs/OFL.txt dist/Inter-OFL.txt
for license in three/LICENSE @mapbox/vector-tile/LICENSE.txt @mapbox/point-geometry/LICENSE earcut/LICENSE pbf/LICENSE polygon-clipping/LICENSE.md robust-predicates/LICENSE; do
  name=${license%/*}
  cp "node_modules/$license" "dist/${name##*/}-LICENSE.txt"
done
sed -n '/^## License/,$p' node_modules/splaytree/Readme.md > dist/splaytree-LICENSE.txt
grep -q 'Copyright' dist/splaytree-LICENSE.txt
if grep -RIlE 'supabase|google-analytics|googletagmanager|yourplace3d.github.io|serviceWorker.register' dist; then
  echo 'Unexpected hosted-site code in the build' >&2
  exit 1
fi
tar --sort=name --format=gnu --owner=0 --group=0 --numeric-owner --mtime=@0 --mode='u=rwX,go=rX' -cf - -C dist . | gzip -n -9 > city.tgz
if [[ ${1:-} == --check ]]; then
  mkdir shipped
  base64 -d "$runtime/city.b64.template" > shipped/city.tgz
  (cd shipped && sha256sum --check "$runtime/city.sha256.template" && tar xzf city.tgz && rm city.tgz)
  diff -qr dist shipped
else
  base64 city.tgz > "$runtime/city.b64.template"
  sha256sum city.tgz > "$runtime/city.sha256.template"
fi
