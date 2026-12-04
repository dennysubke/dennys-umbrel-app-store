#!/bin/sh
set -eu
umask 077
# Keep signing keys through updates. The pinned server builds recovery links
# without the port or /auth prefix. Adapt its two email templates at startup.
work=$(mktemp -d)
cd "$work"
for path in /app/*; do
  case "${path##*/}" in Templates|keystore) continue ;; esac
  ln -s "$path" .
done
mkdir -p /state/keystore
ln -s /state/keystore keystore
cp -R /app/Templates Templates
for pair in ConfirmEmail:confirm_link ResetAccountPassword:reset_link; do
  name=${pair%:*}
  key=${pair#*:}
  for file in "Templates/$name.html" "Templates/$name.txt"; do
    sed -i "s|{{$key}}|${IDENTITY_SERVER_URL}/account/confirm?{{ ($key \\| string.split '?') \\| array.last }}|g" "$file"
  done
done
exec /app/Streetwriters.Identity
