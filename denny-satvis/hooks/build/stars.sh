#!/bin/sh
set -eu
# Deep Star Maps are optional. Never deploy a partial or changed cube map.
mkdir -p /tmp/stars
cd /tmp/stars
if cut -c67- /tmp/stars.sha256 | xargs -P 3 -n 1 sh -ec '
  curl -fsSL --retry 2 --max-time 40 "https://satvis.space/data/starmap/$1" -o "$1"
' sh && sha256sum -c /tmp/stars.sha256; then
  mv ./*.webp /app/data/starmap/
else
  echo "Using the bundled Tycho sky map." >&2
fi
