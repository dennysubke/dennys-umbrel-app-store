#!/bin/sh
set -eu
umask 077
export CONFIG=/opt/config/config.json
if [ ! -s "$CONFIG" ]; then
  : "${NODEBB_ADMIN_PASSWORD:?}" "${NODEBB_DB_PASSWORD:?}" "${NODEBB_URL:?}"
  node -e 'const fs=require("fs"); const p="install/data/defaults.json"; const d=JSON.parse(fs.readFileSync(p)); d.registrationType="disabled"; d.activitypubEnabled=0; fs.writeFileSync(p, JSON.stringify(d))'
  echo 'Preparing the forum'
  ./nodebb setup --config="$CONFIG" --skip-build >/dev/null 2>&1
  test -s "$CONFIG"
fi
unset NODEBB_ADMIN_PASSWORD NODEBB_DB_PASSWORD
if [ ! -s build/public/nodebb.min.js ]; then
  echo 'Compiling forum assets'
  ./nodebb build --config="$CONFIG"
fi
exec node loader.js --config="$CONFIG" --no-silent --no-daemon
