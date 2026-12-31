#!/bin/sh
set -eu
umask 022
commit=c141c16fe294ad84e60594c5f8658826bb3784e0
sha256=ce2caf45aa7a65aaada2ab36c6e67c448582bfb36dd484656bed76d5ab288011
revision="$sha256-viewer1"
cd /cache

# Finish recovery if power was lost while promoting a checked download.
if [ ! -e current ] && [ -d previous ]; then mv previous current; fi
rm -rf work previous
if [ -f current/revision ] && [ "$(cat current/revision)" = "$revision" ] &&
   [ -s current/docs/index.html ] && [ -s current/docs/templates.json ] &&
   [ -s current/docs/press.js ] && [ -s current/docs/studio.js ]; then
    echo "Using the installed Open Stationery collection."
    exit 0
fi

# Nothing from the archive runs on the server. Keep the last good copy
# available until the entire new download has passed verification.
mkdir -p work/release
trap 'rm -rf work' EXIT
echo "Downloading Open Stationery $commit from GitHub."
curl --fail --silent --show-error --proto '=https' --retry 3 --connect-timeout 20 \
     --speed-time 90 --speed-limit 1024 --max-time 1200 \
     "https://codeload.github.com/peetzweg/openstationery/tar.gz/$commit" -o work/source.tar.gz
echo "$sha256  work/source.tar.gz" | sha256sum -c -
tar -xzf work/source.tar.gz -C work/release --strip-components=1 \
    "openstationery-$commit/docs" "openstationery-$commit/LICENSE" "openstationery-$commit/LICENSES"
for item in index.html templates.json press.js viewer.js studio.js studio.css fonts.txt credits.txt; do
    test -s "work/release/docs/$item"
done
cp work/release/LICENSE work/release/docs/LICENSE.txt
cp work/release/LICENSES/CC-BY-4.0.txt work/release/docs/
# The first gallery observation can otherwise fire before studio.js defines
# designURL. Re-observation inside the pagination callback stays unchanged.
viewer=work/release/docs/viewer.js
test "$(grep -c '^loader[.]observe(' "$viewer")" = 1
sed -i '/^loader[.]observe(/s/.*/document.addEventListener("DOMContentLoaded", () => { & }, {once: true});/' "$viewer"
echo "$revision" > work/release/revision
if [ -d current ]; then mv current previous; fi
mv work/release current
rm -rf previous
echo "Open Stationery is ready."
