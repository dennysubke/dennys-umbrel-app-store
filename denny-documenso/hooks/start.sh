#!/bin/sh
set -eu
umask 077
cert=$NEXT_PRIVATE_SIGNING_LOCAL_FILE_PATH
state=$(dirname "$cert")
chmod 700 "$state"
chmod 600 .documenso-license.json

# Do not replace an installed key if a restore is incomplete.
if [ ! -e "$cert" ]; then
  if [ -e "$state/initialized" ]; then
    echo "Missing Documenso signing key. Restore the signing folder from backup." >&2
    exit 1
  fi
  work=$(mktemp -d)
  trap 'rm -rf "$work"' EXIT
  openssl req -new -x509 -newkey rsa:3072 -nodes -sha256 -days 3650 \
    -subj '/CN=Documenso Local Signing' -addext 'basicConstraints=critical,CA:FALSE' \
    -addext 'keyUsage=critical,digitalSignature,nonRepudiation' \
    -keyout "$work/key.pem" -out "$work/cert.pem"
  openssl pkcs12 -export -in "$work/cert.pem" -inkey "$work/key.pem" \
    -passout env:NEXT_PRIVATE_SIGNING_PASSPHRASE -out "$cert.new"
  mv "$cert.new" "$cert"
  rm -rf "$work"
  trap - EXIT
fi
chmod 600 "$cert"
openssl pkcs12 -in "$cert" -passin env:NEXT_PRIVATE_SIGNING_PASSPHRASE -noout

# Match the pinned upstream entrypoint but fail closed on migration errors.
export NEXT_PRIVATE_DIRECT_DATABASE_URL="$NEXT_PRIVATE_DATABASE_URL"
node ../../node_modules/prisma/build/index.js migrate deploy --schema ../../packages/prisma/schema.prisma
if [ ! -e "$state/initialized" ]; then
  node "$(dirname "$0")/owner.mjs"
  touch "$state/initialized"
fi
unset INITIAL_PASSWORD
exec node build/server/main.js
