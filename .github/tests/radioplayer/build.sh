#!/usr/bin/env bash
# Rebuild the static client. Nothing is downloaded by the Umbrel container.
set -euo pipefail
export LC_ALL=C TZ=UTC
here=$(cd "$(dirname "$0")" && pwd)
app="$here/../../../denny-radioplayer"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work"
rev=d23db7ca593f82d05706d99ef448a4e366f81ddc
fetch() {
  curl -fsSL --retry 3 "$1" -o "$2"
  echo "$3  $2" | sha256sum -c
}
fetch "https://codeload.github.com/jailsonsb2/RadioPlayer/tar.gz/$rev" upstream.tgz 69f96aef370bf25d99eb2eb9253eb38c31458c72970d4c9dd593bd49b4e63583
fetch 'https://registry.npmjs.org/@fontsource/poppins/-/poppins-5.3.1.tgz' poppins.tgz 53bade8f81e1527273455c9299d97b1aa91b74f68014bffae6f3583d73de66c1
fetch 'https://raw.githubusercontent.com/animate-css/animate.css/3.5.2/LICENSE' MIT.txt 8b5d420f338f53abcdcfbb7a2eb23d971c70f938b07b38bf611da905a874019c
tar xzf upstream.tgz --strip-components=1
cmp LICENSE "$app/LICENSE"
sed -i 's/[[:space:]]*$//' js/script.js
git apply "$here/umbrel.patch"
tar xzf poppins.tgz
mkdir -p dist/{fonts,css,js}
cp -R "$here/site/." dist/
cp index.html dist/
cp js/script.js dist/js/
cp css/{style,animate,font-awesome.min}.css dist/css/
cp fonts/fontawesome-webfont.woff2 dist/fonts/
for weight in 400 500 600 700; do
  cp "package/files/poppins-latin-$weight-normal.woff2" "dist/fonts/$weight.woff2"
done
cp LICENSE dist/LICENSE.txt
cp package/LICENSE dist/Poppins-OFL.txt
{
  echo 'Font Awesome 4.7.0 by Dave Gandy. Font licensed under SIL OFL 1.1.'
  echo 'Copyright Dave Gandy 2016. All rights reserved.'
  tail -n +2 package/LICENSE
  echo 'Font Awesome CSS 4.7.0 and Animate.css 3.5.2 (MIT)'
  echo 'Copyright (c) 2016 Dave Gandy'
  echo 'Copyright (c) 2017 Daniel Eden'
  cat MIT.txt
} > dist/Notices.txt
for file in dist/js/*.js; do node --check "$file"; done
if [[ ${1:-} == --check ]]; then
  mkdir shipped
  base64 -d "$app/player.b64.template" > player.tgz
  sha256sum -c "$app/player.sha256.template"
  tar xzf player.tgz -C shipped
  diff -qr dist shipped
else
  tar --sort=name --format=gnu --owner=0 --group=0 --numeric-owner --mtime=@0 --mode='u=rwX,go=rX' -cf - -C dist . | gzip -n -9 >player.tgz
  base64 player.tgz > "$app/player.b64.template"
  sha256sum player.tgz > "$app/player.sha256.template"
fi
