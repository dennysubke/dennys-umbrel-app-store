#!/bin/sh
set -eu

cd "$(dirname -- "$0")"
sha256sum --strict --check sha256 >&2
umask 077
runtime=$(mktemp -d "${TMPDIR:-/tmp}/roninui.XXXXXXXX")
tar -xzf roninui.tgz --no-same-owner -C "$runtime"
cd "$runtime"
exec node .output/server/index.mjs
