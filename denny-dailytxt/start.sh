#!/bin/sh
set -eu
umask 077
cd /
# Registration is enabled only on a fresh instance. Later, the owner can
# temporarily reopen it from the authenticated admin panel.
if [ -e /data/users.json ]; then
  export ALLOW_REGISTRATION=false
else
  export ALLOW_REGISTRATION=true
fi
# The upstream backend prints its session secret to stdout during startup.
# Neither that stream nor access logs belong in a diary installation.
/usr/local/bin/dailytxt >/dev/null &
backend=$!
unset SECRET_TOKEN ADMIN_PASSWORD
nginx -c /etc/diary.conf -g 'daemon off;' &
web=$!
trap 'kill -TERM "$backend" "$web" 2>/dev/null || true; wait; exit 0' TERM INT
wait -n || true
kill -TERM "$backend" "$web" 2>/dev/null || true
wait || true
exit 1
