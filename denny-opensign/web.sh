#!/bin/sh
set -eu
# Use the PDF.js worker shipped with this exact client instead of fetching
# executable code from unpkg each time a document is opened.
cp -R build server.cjs /tmp/
cp node_modules/pdfjs-dist/legacy/build/pdf.worker.min.mjs /tmp/build/
cd /tmp
sed -i 's|//unpkg.com/pdfjs-dist@[^/]*/legacy/build/pdf.worker.min.mjs|/pdf.worker.min.mjs|g' build/assets/main-*.js
grep -q '`/pdf.worker.min.mjs`' build/assets/main-*.js
sed -i 's|https://cdn.opensignlabs.com/webfonts/times.ttf|/api/public/times.ttf|g' build/assets/const-*.js
# Upstream's pre-release build queried the previous GitHub release for this label.
printf '%s\n' 'v3.3.4' > build/version.txt
exec sh /usr/src/app/entrypoint.sh node server.cjs
