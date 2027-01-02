#!/bin/sh
set -eu
# Apply MyFin's runtime URL substitution to a temporary copy. Keep the image read-only.
mkdir -p /tmp/html
cp -R /usr/share/nginx/html/. /tmp/html/
grep -qF 'myfin-api-url-placeholder' /tmp/html/assets/*.js
sed -i 's|myfin-api-url-placeholder|/api|g' /tmp/html/assets/*.js
exec nginx -g 'daemon off;'
