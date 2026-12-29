#!/bin/sh
set -eu
umask 077
cd /go
wf=/go/cmd/writefreely/writefreely
cat > /tmp/config.ini <<EOF
[server]
bind = 0.0.0.0
port = 8080
keys_parent_dir = /data
hash_seed = ${HASH_SEED:?}

[database]
type = sqlite3
filename = /data/journal.db

[app]
site_name = WriteFreely
host = ${BLOG_URL:?}
single_user = true
open_registration = false
federation = false
private = true
public_stats = false
webfonts = true
EOF
if [ ! -e /data/journal.db ]; then
    test ! -e /data/keys
    "$wf" -c /tmp/config.ini keys generate
    "$wf" -c /tmp/config.ini db init
    "$wf" -c /tmp/config.ini user create --admin "journal:${OWNER_PASSWORD:?}" >/dev/null 2>&1
    touch /data/initialized
fi
unset OWNER_PASSWORD HASH_SEED
test -f /data/initialized && test -s /data/journal.db || exit 1
test -s /data/keys/cookies_auth.aes256
exec "$wf" -c /tmp/config.ini
