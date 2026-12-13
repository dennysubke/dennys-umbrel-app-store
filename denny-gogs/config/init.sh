#!/bin/sh
set -eu
umask 077

# Never reset credentials, replace a partial restore or open the installer.
if [ -e /data/gogs ]; then
    if [ ! -s /data/gogs/conf/app.ini ] || [ ! -s /data/gogs/data/gogs.db ]; then
        echo 'Incomplete Gogs data. Restore the configuration and database together.' >&2
        exit 1
    fi
    exit 0
fi

# Stage a complete installation on the same filesystem before publishing it.
mkdir -p /data/git
stage=$(mktemp -d /data/.gogs-XXXXXXXX)
export GOGS_CUSTOM="$stage"
mkdir -p "$stage/conf" "$stage/data" "$stage/log"
secret=$(od -An -N32 -tx1 /dev/urandom | tr -d ' \n')
[ "${#secret}" -eq 64 ]
sed "s/@@SECRET@@/$secret/" /etc/gogs/app.ini > "$stage/conf/app.ini"
sed -e "s|/data/gogs/|$stage/|g" \
    -e 's/^START_SSH_SERVER = true/START_SSH_SERVER = false/' \
    -e '/^\[server\]$/a HTTP_ADDR = 127.0.0.1' "$stage/conf/app.ini" > /tmp/first.ini

# Only 'web' creates all the tables needed by 'admin create-user'.
# This container has no network beyond loopback.
gogs=/app/gogs/gogs
"$gogs" web --config /tmp/first.ini &
pid=$!
trap 'kill "$pid" 2>/dev/null || true' EXIT
count=0
until curl -fs --max-time 2 http://127.0.0.1:3000/healthcheck >/dev/null; do
    kill -0 "$pid"
    count=$((count + 1))
    [ "$count" -lt 90 ] || exit 1
    sleep 1
done
kill "$pid"
wait "$pid" || true
trap - EXIT
"$gogs" admin create-user --config /tmp/first.ini --name umbrel \
    --email umbrel@example.invalid --password "$INITIAL_PASSWORD" --admin
test -s "$stage/data/gogs.db"
mv "$stage" /data/gogs
