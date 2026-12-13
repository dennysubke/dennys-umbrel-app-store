#!/bin/sh
# Provision an offline server exactly once. The normal server never sees INITIAL_PASSWORD.
set -eu
umask 077
cd /data
chmod 0700 .
if [ -e server ]; then
    streams='server/data/jetstream/$G/streams'
    if [ ! -s server/chatto.toml ] || [ ! -s "$streams/EVT/meta.inf" ] ||
       [ ! -s "$streams/KV_ENCRYPTION_KEYS/meta.inf" ]; then
        echo "Incomplete Chatto storage. Restore the entire server folder together." >&2
        exit 1
    fi
    exit 0
fi

# Stage on the same filesystem so an interruption cannot publish a half-created account.
stage=$(mktemp -d /data/.initial-XXXXXX)
cd "$stage"
/chatto init --with-search
/chatto run &
pid=$!
trap 'kill -TERM "$pid" 2>/dev/null || true' EXIT
for n in $(seq 1 90); do
    kill -0 "$pid"
    if [ -S /tmp/chatto/operator.sock ] && wget -q -T 2 -O /dev/null http://127.0.0.1:4000/readyz; then
        break
    fi
    sleep 1
done
printf '%s\n' "$INITIAL_PASSWORD" | /chatto operator user create \
    --login founder --display-name Owner --role owner --password-stdin >/dev/null
/chatto operator user get --login founder >/dev/null
kill -TERM "$pid"
wait "$pid"
trap - EXIT
cd /data
mv "$stage" server
