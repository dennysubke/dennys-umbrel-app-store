#!/bin/sh
set -eu
# GitHub tarballs normally contain LFS pointers. The checked archive pins both
# the filenames and the hashes. Never let a pointer become a public asset.
fetch_assets() {
  export base="https://media.githubusercontent.com/media/Flowm/$1/$2"
  find public -type f \( -name '*.jpg' -o -name '*.webp' -o -name '*.glb' \) -print0 |
    xargs -0 -P 4 -n 1 sh -ec '
      digest=$(sed -n "s/^oid sha256://p" "$1")
      test "${#digest}" = 64
      curl -fsSL --retry 4 --max-time 120 "$base/$1" -o "$1.part"
      echo "$digest  $1.part" | sha256sum --check --status
      mv "$1.part" "$1"
    ' sh
}
fetch_assets satvis efa8280485522898b9a0c78730db54ef781d06fa
cd data/models
fetch_assets satvis-3d-models 31ca896dcd278f4778ff8e06f0948834bcac2c58
