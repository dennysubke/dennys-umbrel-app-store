#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
case "${1:-}" in web|server) part=$1 ;; *) echo "Use get-source.sh server or get-source.sh web" >&2; exit 1 ;; esac
dest="Hypersomnia-4.5.0-$part"
git clone --branch 4.5.0 --depth 1 --recursive --shallow-submodules https://github.com/TeamHypersomnia/Hypersomnia.git "$dest"
test "$(git -C "$dest" rev-parse HEAD)" = 6388105856a7d93d1b322f137c3a8a65bea76277
cp -a "$part/changes/." "$dest/"
(cd "$dest" && sha256sum --quiet -c "../$part/SHA256SUMS")
echo "Verified $dest"
