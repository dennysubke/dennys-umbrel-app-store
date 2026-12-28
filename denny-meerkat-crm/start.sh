#!/bin/sh
set -eu
# Decode the full storage digest: truncating hexadecimal text to 32
# characters can fail Meerkat's distinct-byte check on a fresh install.
test "${#MEERKAT_KEY}" -ge 32 || exit 1
hex=$(printf '%s' "$MEERKAT_KEY" | sha256sum)
hex=${hex%% *}
test "${#hex}" -eq 64
encode_key() {
  while [ -n "$hex" ]; do
    rest=${hex#??}
    pair=${hex%"$rest"}
    printf "\\$(printf '%03o' "0x$pair")"
    hex=$rest
  done
}
ENCRYPTION_KEY=$(encode_key | base64)
test "${#ENCRYPTION_KEY}" -eq 44
unset hex
export ENCRYPTION_KEY
unset MEERKAT_KEY
exec /app/meerkat
