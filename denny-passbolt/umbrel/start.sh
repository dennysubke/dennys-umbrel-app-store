#!/bin/bash
set -euo pipefail
umask 077
[[ "$APP_FULL_BASE_URL" =~ ^https://[a-zA-Z0-9.-]+\.local:[0-9]+$ ]]
[[ "$UMBREL_SETUP_PASSWORD" =~ ^[0-9a-f]{64}$ ]]
export UMBREL_SETUP_DIGEST="$(printf %s "$UMBREL_SETUP_PASSWORD" | sha256sum | cut -d' ' -f1)"
unset UMBREL_SETUP_PASSWORD

# Pin the authority before passing the external port to PHP. Debian's stock
# fastcgi_params discards the port, which breaks extension and invite URLs.
sed -e "s|@authority@|${APP_FULL_BASE_URL#https://}|g" -e "s|@port@|${APP_FULL_BASE_URL##*:}|g" \
    /opt/umbrel/passbolt.conf > /etc/nginx/sites-available/nginx-passbolt.conf
nginx -t
exec /docker-entrypoint.sh
