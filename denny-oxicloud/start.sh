#!/bin/sh
set -eu

# OxiCloud 0.10.1 ships a standalone signing worker. Chromium fetches a
# module service worker without the Umbrel gateway cookie and refuses the
# resulting login redirect. Change only the registration type, keeping the
# worker, scope, signed requests and authentication on every path intact.
cd /app/static
test -s service-worker.js
registration='(serviceWorker\.register\([^)]{0,180}service-worker\.js[^)]{0,40}type:[[:space:]]*["`'\''])'
# Match once, also on a restart of the same writable container layer.
pattern="$registration(module|classic)"
matches=$(grep -El "$pattern" _app/immutable/*/*.js) || exit 1
set -f
set -- $matches
if [ "$#" -ne 1 ] || [ "$(grep -Eo "$pattern" "$1" | wc -l)" -ne 1 ]; then
    echo 'Unexpected OxiCloud worker registration' >&2
    exit 1
fi
if grep -Eq "${registration}module" "$1"; then
    sed -Ei "s/${registration}module/\\1classic/" "$1"
fi
grep -Eq "${registration}classic" "$1"
# tower-http prefers precompressed siblings over the edited JS.
rm -f "$1.br" "$1.gz"
cd /app
exec /usr/local/bin/oxicloud
