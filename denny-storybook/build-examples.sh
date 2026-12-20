#!/bin/sh
set -eu
cd /workshop
# Reuse the last successful build while its inputs are unchanged.
key=$(sha256sum package*.json config/* stories/* /build-examples.sh | sha256sum | cut -d' ' -f1)
if [ -f /cache/version ] && [ "$(cat /cache/version)" = "$key" ] &&
   [ -s /cache/site/index.html ] && [ -s /cache/site/iframe.html ] && [ -s /cache/site/index.json ]; then
  echo 'Using cached Storybook examples'
  exit 0
fi

rm -rf /cache/work
mkdir -p /cache/work/project
trap 'rm -rf /cache/work' EXIT
cp -R package*.json config stories /cache/work/project/
cd /cache/work/project
npm ci --ignore-scripts --no-audit --no-fund --fetch-retries=3
npm run build -- --quiet
for file in index.html iframe.html index.json; do
  test -s "storybook-static/$file"
done
# Only a finished static site is ever selected as the document root.
rm -rf /cache/site
mv storybook-static /cache/site
printf '%s\n' "$key" > /cache/version
