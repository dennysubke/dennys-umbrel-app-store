#!/bin/sh
set -eu
# Encode 32 bytes of the separate, stable storage secret for Meerkat.
test "${#MEERKAT_KEY}" -ge 32 || { echo 'Storage seed too short' >&2; exit 1; }
ENCRYPTION_KEY=$(printf '%.32s' "$MEERKAT_KEY" | base64)
export ENCRYPTION_KEY
unset MEERKAT_KEY
exec /app/meerkat
