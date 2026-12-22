#!/bin/bash
set -euo pipefail
umask 077

# Preserve upstream routing, upload limits and security headers on a high port.
sed 's/listen 80;/listen 8080;/' /etc/nginx/conf.d/default.conf > /tmp/dronelog.conf
grep -q 'listen 8080;' /tmp/dronelog.conf
nginx -e stderr -t -c /opt/umbrel/nginx.conf

# The sync control should only appear after the owner has selected a folder.
if [[ -d /flight-logs ]]; then
    export SYNC_LOGS_PATH=/flight-logs
fi

/app/open-dronelog &
api=$!
unset DEFAULT_PROFILE_PASSWORD PROFILE_CREATION_PASS
nginx -e stderr -c /opt/umbrel/nginx.conf -g 'daemon off;' &
web=$!

# Stop both processes together so a failed API never leaves a static UI running.
shutdown() {
    kill -QUIT "$web" 2>/dev/null || true
    kill -TERM "$api" 2>/dev/null || true
    wait "$web" "$api" 2>/dev/null || true
}
trap 'shutdown; exit 0' TERM INT
wait -n "$api" "$web" || true
shutdown
exit 1
