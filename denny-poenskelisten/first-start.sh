#!/bin/sh
set -eu
# Generate one native invitation only for a new installation. Never print it.
if [ ! -e /app/files/data.db ] && [ ! -e /app/files/config.json ]; then
    touch /app/files/.initial-setup
    export generateinvite=true
fi
exec /app/entrypoint.sh
