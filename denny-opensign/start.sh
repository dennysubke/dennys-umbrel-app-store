#!/bin/sh
set -eu
umask 077
: "${MASTER_KEY:?Missing Parse key}"
# Keep the issuer stable across reboots and backups. Never silently replace a
# damaged identity. OpenSign reads the PKCS#12 bundle from its environment.
cd /var/lib/opensign/identity
if [ ! -e signing.p12 ] && [ ! -e passphrase ]; then
  openssl rand -hex 32 > passphrase.new
  openssl req -new -x509 -newkey rsa:3072 -nodes -sha256 -days 3650 \
    -subj '/CN=OpenSign on Umbrel/O=Local document signing' \
    -addext 'basicConstraints=critical,CA:FALSE' \
    -addext 'keyUsage=critical,digitalSignature,nonRepudiation' \
    -out /tmp/issuer.crt -keyout /tmp/issuer.key
  openssl pkcs12 -export -in /tmp/issuer.crt -inkey /tmp/issuer.key \
    -passout file:passphrase.new -out signing.p12.new
  rm /tmp/issuer.key /tmp/issuer.crt
  mv passphrase.new passphrase
  mv signing.p12.new signing.p12
fi
openssl pkcs12 -in signing.p12 -passin file:passphrase -noout
PASS_PHRASE=$(cat passphrase)
PFX_BASE64=$(openssl base64 -A -in signing.p12)
export PASS_PHRASE PFX_BASE64

# Keep upstream's templates and database migrations available. OpenSign
# writes temporary PDFs and keystores relative to the working directory.
cd /usr/src/app
mkdir -p /tmp/runtime/exports
for path in ./*; do
  case "$path" in ./files|./exports|./public) continue ;; esac
  ln -s "$PWD/${path#./}" /tmp/runtime/
done
cp -R public /tmp/runtime/
ln -s "$PWD/font/times.ttf" /tmp/runtime/public/times.ttf
ln -s /var/lib/opensign/files /tmp/runtime/files
for template in files/*.html files/*.txt; do
  cp "$template" /tmp/runtime/files/
done
cd /tmp/runtime
if [ -f /var/lib/opensign/identity/smtp.env ]; then
  exec node --env-file=/var/lib/opensign/identity/smtp.env index.js
fi
exec node index.js
