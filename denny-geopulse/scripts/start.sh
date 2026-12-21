#!/bin/sh
set -eu
umask 077
# GeoPulse needs a persistent base64 key for encrypted settings. Publish the
# file only after generation succeeds and never overwrite an existing key.
key=/app/keys/ai-encryption-key.txt
if [ ! -e "$key" ]; then
    tmp=$(mktemp /app/keys/.key-XXXXXX)
    trap 'rm -f "$tmp"' EXIT
    head -c 32 /dev/urandom | base64 > "$tmp"
    test "$(base64 -d "$tmp" | wc -c)" -eq 32
    mv "$tmp" "$key"
    trap - EXIT
fi
test -s "$key" || { echo "Restore the GeoPulse key from backup." >&2; exit 1; }
exec geopulse
