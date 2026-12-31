#!/bin/sh
set -eu
umask 077
cd /opt/PasswordPusher
mkdir -p storage/db
[ -w storage/db ] || exit 71
exec >/dev/null 2>&1
key=$(printf '%s' "${PWPUSH_MASTER_KEY:?}" | sha256sum)
export PWPUSH_MASTER_KEY="${key%% *}"
test "${#PWPUSH_MASTER_KEY}" -eq 64
exec /usr/local/bin/docker-entrypoint
